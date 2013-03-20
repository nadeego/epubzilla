#!/usr/bin/python

"""epubzilla.py: a python library for creating, editing and extracting data from EPUB files

__author__: "Nicholas O'Deegan"
__license__: "GPLv3"
__version__: "0.2.0"
__email__: "odeegan@gmail.com"
"""


from lxml import etree
import os.path
import zipfile



PATH_TO_CONTAINER_XML = "META-INF/container.xml"

CONTAINER_NSMAP = {'n':'urn:oasis:names:tc:opendocument:xmlns:container'}

PACKAGE_NSMAP = {'opf':'http://www.idpf.org/2007/opf',
                 'dc':'http://purl.org/dc/elements/1.1/',
                 'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
                 'dcterms': 'http://purl.org/dc/terms/'}



class Epub(object):
  
    def __init__(self):
        self.filename = None
        self.package = Package()
        self.parts = []
        self.images = []
        self.css = []
        self._cover = None

    
    
    
    
    
    def __getattr__(self, name):
        """ """
        for element in getattr(self.package, name):
            if element.tag.localname == name:
                return element

    @property
    def title(self):
        """Returns the EPUBS title"""
        return self.metadata.get('title')
     
    @title.setter
    def title(self, string):
        print "adding title: %s" %string
           
    @property
    def author(self):
        """Returns the value of the 'file-as' attribute of the first creator
        listed in the manifest file. If the attribute is not present, it returns
        the text value enclosed by the creator tag."""
        
        for item in self.metadata:
            if item.tag.localname == "creator":
                if  'file-as' in item.tag:
                    return item.tag['file-as']
                else:
                    return item.tag.text
     
    @property
    def cover(self):
        if self._cover:
            return self._cover       
        for element in self.metadata:
            if element.tag.localname == 'meta' and 'name' in element.tag.attributes:
                if element.tag['name'] == 'cover':
                    self._cover = self.manifest.getElementById(element.tag['content'])
                    return self._cover
        return None
                 
        
    @staticmethod
    def from_file(epub_file):
        
        """Creates an instance of Epub from an epub file
           Accepts epub_file as the fullpath to file or a file object 
        """
        self = Epub()

        #TODO: zipfile.ZipFile accepts a filename or a fileobject.
        # That seems ambiguous. We should probably create a 
        # separate method to create an EPUB from a file object to be more
        # clear.
         
        if (isinstance(epub_file, file)):
            self.filename = file.name
            
        if (isinstance(epub_file, str)):
            self.filename = epub_file

        try:
            archive = zipfile.ZipFile(epub_file)
        except Exception:
            print 'Could not open zipfile "%s" \n' %self.filename

        # parse container.xml for full path to content.opf file
        container_xml = archive.read(PATH_TO_CONTAINER_XML)
        container_xml_tree = etree.fromstring(container_xml)
        fullpath = container_xml_tree.xpath('n:rootfiles/n:rootfile/@full-path',
                                             namespaces=CONTAINER_NSMAP)[0]

        # Each major XML element in the content.opf file is mapped to its own class.
        # This dict maps those classes to the XPaths that point to the corresponding XML
        # element.
        # 
        # for example: the XPath "opf:package" points to the '<package>' XML element
        #              which is mapped to the Package class
        element_map = [ {'name': 'package', 
                         'class': Package,
                         'element_xpath': '/opf:package'},
                        {'name': 'metadata',
                         'class': MetaData,
                         'element_xpath': '/opf:package/opf:metadata',
                         'sub_element_class': Element,
                         'sub_element_xpath': "./*"},
                        {'name': 'manifest',
                         'class': Manifest,
                         'element_xpath': '/opf:package/opf:manifest',
                         'sub_element_class': ManifestElement,
                         'sub_element_xpath': 'opf:item'},
                        {'name': 'spine',
                         'class': Spine,
                         'element_xpath': '/opf:package/opf:spine',
                         'sub_element_class': Element,
                         'sub_element_xpath': 'opf:itemref'},
                        {'name': 'guide',   
                         'class': Guide,
                         'element_xpath': '/opf:package/opf:guide',
                         'sub_element_class': Element,
                         'sub_element_xpath': 'opf:reference',
                         'optional': True}]
   

        tree = etree.fromstring(archive.read(fullpath))
        
        for element_type in element_map:
            try:
                element_tree = tree.xpath(element_type['element_xpath'], namespaces=PACKAGE_NSMAP)[0]
            except IndexError as e:
            # If the element is marked as optional, just keep going if we don't find it.
                if element_type['optional']:
                    continue
                else:
                    print element_type

            element = getattr(self, element_type['name'])
            
            # Step through the attrib dict and replace each key with its localname version
            # i.e. if the key is '{namespace}event', replace it with 'event'.
            # There *shouldn't* be any collisions.
            #element.tag.attributes = { etree.QName(key).localname: value for key,value in element_tree.attrib.iteritems() }
            element.tag.attributes = element_tree.attrib
            element.tag.name = etree.QName(element_tree).localname
            element.tag.namespace = etree.QName(element_tree).namespace
            element.text = element_tree.text
           
            if 'sub_element_class' in element_type:
                sub_element_tree = element_tree.xpath(element_type['sub_element_xpath'], namespaces=PACKAGE_NSMAP)
                for k in sub_element_tree:
                    sub_element_class = element_type['sub_element_class']()
                    #sub_element_class.tag.attributes = { etree.QName(key).localname: value for key,value in k.attrib.iteritems() }
                    sub_element_class.tag.attributes = k.attrib
                    sub_element_class.tag.text = k.text
                    sub_element_class.tag.name = etree.QName(k.tag).localname
                    sub_element_class.tag.namespace = etree.QName(k.tag).namespace                              
                    element.append(sub_element_class)

                    # if we just created a ManifestElement, we need to additionally
                    # pass it a reference to the epub archive and the dirname
                    # contained in the fullpath in order for it to access the file
                    # it points to
                    if type(sub_element_class) == ManifestElement:
                        # fullpath is the path to the content.opf file.
                        # This should also be the path to the manifest item files.
                        sub_element_class.basedir = os.path.dirname(fullpath)
                        sub_element_class.archive = archive                      

            # If we just created the spine element, we need to pass it
            # a reference to the manifest. This will enable the spine element to access
            # manifeset elements directly
            # note: this assumes the manifest element has alreay been created
            if element_type['name'] == 'spine':
                self.spine.manifest = self.manifest

        # read in the items from the manifest             
        for element in self.manifest:
            if element.isDocument():
                pass           
            if element.isImage():
                self.images.append(element)               
            if element.isCSS():
                self.css.append(element)
            if element.isTOC():
                pass
    
        # create an array called parts that references elements
        # listed in the spine      
        for itemref in self.spine.list:
            self.parts.append(self.manifest.getElementById(itemref.tag.attributes['idref']))

        return self    


class Tag(object):
    def __init__(self, owner=None, namespace="", text="", attributes={}):
        self.owner = owner
        self.localname = ""
        self.attributes = attributes
        self.text = text 
        self._namespace = namespace

    @property
    def name(self):
        return '{%s}%s' %(self.namespace, self.localname)
    
    @name.setter
    def name(self, name):
        if '}' in name:
            ns, ln = name.split('}') 
            self.namespace = ns
            self.localname = ln
        else:
            self.localname = name

    @property
    def namespace(self):
        if self._namespace:
            return self._namespace
        else:
            return self.owner.namespace

    @namespace.setter
    def namespace(self, namespace):
        self._namespace = namespace
      
    # methods to make the tag object mimic a dictionary
    
    def __getitem__(self, key):
        return self.attributes[key]
    
    def __setitem__(self, key, value):
        self.attributes[key] = value

    def iteritems(self):
        return self.attributes.iteritems()

    def __contains__(self, key):
        return key in self.attributes
    
    def iterkeys(self):
        return self.attributes.iterkeys()

    def __repr__(self):
        return "class <Epub.Tag>"
    

class Element(object):
    
    def __init__(self):
        # this should generate rather than just display the xhtml
        self.parent = None
        self.tag = Tag(owner = self)
        self._namespace = None
        self.parent = None
       
    @property
    def namespace(self):
        """This gets the parent's namespace."""
        
        if self.parent:
            return self.parent.tag.namespace
        return ""

    def __repr__(self):
        return "class <Epub.Element>"      
    
    def _xml_tree(self, root = None, tree = None):
        """Creates an lxml etree structure
           Returns both the etree and the root"""
        if tree and root != None:
            subelement = tree.SubElement(root, self.tag.name, attrib=self.tag.attributes)
            subelement.text = self.tag.text
        else:
            root = etree.Element(self.tag.localname, nsmap=PACKAGE_NSMAP)
            root.set("xmlns", self.tag.namespace)
            for key, value in self.tag.attributes.iteritems():
                root.set(key, value)            
                root.text = self.tag.text
            return (etree, root)

    def to_string(self):
        etree, root = self._xml_tree()
        return etree.tostring(root, pretty_print=True)

class CompositeElement(Element):
    
    def __init__(self):
        super(CompositeElement, self).__init__()
        self.list = []

    def __repr__(self):
        return "class <Epub.CompositeElement>"
    
    def append(self, element):
        element.parent = self
        self.list.append(element)

    def add_sub_element(self, tag, text="", attributes={}):      
        """ Create an appropriate subelement and append it to this
        CompositeElement's list """
        raise Exception("add_sub_element is not implemented")

    def __len__(self):
        return len(self.list)

    def __getitem__(self, index):
        return self.list[index]

    def __setitem__(self, index, value):
        """ only use when explicitly setting a member of its list element"""
        self.list[index] = value    

    def __getattr__(self, name):
        """if there more than one element with the same tag name, this 
        returns them as a list of elements"""
        newlist = []
        for element in self.list:
            if element.tag.localname == name:
                newlist.append(element)
        return newlist


    def _xml_tree(self, root = None, tree = None):
        """Creates an lxml etree structure. If there are child elements,
        it will add them to the tree. Returns both the etree and the root"""
        
        #TODO: do I include the xml declaration?
        #  xml_declaration=True
        
        if tree and root != None:
            subelement = tree.SubElement(root, self.tag.name, attrib=self.tag.attributes)
            subelement.text = self.tag.text
            for child in self.list:
                child._xml_tree(root = subelement, tree = tree)
        else:           
            root = etree.Element(self.tag.localname, nsmap=PACKAGE_NSMAP)
            # set default namespace
            root.set("xmlns", self.tag.namespace)
            for key, value in self.tag.attributes.iteritems():
                root.set(key, value)
                root.text = self.tag.text
            for subelement in self.list:
                subelement._xml_tree(root = root, tree = etree)
   
            return (etree, root)


class Package(CompositeElement):
    """A class representing the package XHTML element found in the contents.opf
    file of an epub
    """    
        
    def __init__(self):
        super(Package, self).__init__()
        self.tag.name = "package"
        self.tag.attributes = {u"version": "2.0",
                               u"unique-identifier" : "id"}

        # default XML namespace for children of the package element
        self.tag.namespace = PACKAGE_NSMAP['opf']
        self.append(MetaData())
        self.append(Manifest())
        self.append(Spine())
        self.append(Guide())
                    
    def __repr__(self):
        return "class <Epub.Package>"


class MetaData(CompositeElement):
    """A class representing the metadata XHTML element found in the contents.opf
    file of an epub
    """    
    def __init__(self):
        super(MetaData, self).__init__()
        self.tag.name = "metadata"


    def __repr__(self):
        return "class <Epub.MetaData>"


    def add_sub_element(self, tag, text="", attributes={}):       
        """creates a subelement of this element"""        
        self.append()
        
  
    def get(self, tag):
        for element in self.list:
            if tag == element.tag.localname:
                return element.tag.text



class Spine(CompositeElement):
    """A class representing the spine XHTML element found in the contents.opf
    file of an epub
    """
    def __init__(self):
        super(Spine, self).__init__()
        self.tag.name = "spine"
        self.manifest = None
        
    def __repr__(self):
        return "class <Epub.Spine>"
    
    def get_manifest_element(self, element):
        for item in self.manifest:
            if element.tag['idref'] == item.tag['id']:
                return item
        return None


class Guide(CompositeElement):
    """A class representing the guide XHTML element found in the contents.opf
    file of an epub
    """    
    def __init__(self):
        super(Guide, self).__init__()
        self.tag.name = "guide"
  
    def __repr__(self):
        return "class <Epub.Guide>"


class Manifest(CompositeElement):
    """A class representing the manifest XHTML element found in the contents.opf
    file of an epub
    """    
    def __init__(self):
        super(Manifest, self).__init__()
        self.tag.name = "manifest"

    def __repr__(self):
        return "class <Epub.Manifest>"

    def getElementById(self, element_id):
        for element in self.list:
            if element.tag['id'] == element_id:    
                return element
        raise Exception("Could not find element with id=%s in the manifest" %element_id)
            


class ManifestElement(CompositeElement):
    """A class representing the 'item' XHTML element in an epub manifest.
    """

    def __init__(self):
        super(ManifestElement, self).__init__()
        self.archive = None
        self.basedir = "" 
               
    def isImage(self):
        return 0 in [x.find('image') for x in self.tag.attributes.values()]
    
    def isDocument(self):
        return 0 in [x.find('application/xhtml+xml') for x in self.tag.attributes.values()]
    
    def isTOC(self):
        return 0 in [x.find('application/x-dtbncx+xml') for x in self.tag.attributes.values()]

    def isCSS(self):
        return 0 in [x.find('text/css') for x in self.tag.attributes.values()]
       
    def get_file(self):   
        """
        @return: the file referenced in the manifest as a string
        """
        
        return self.archive.read(self.basedir 
                                 + "/"
                                 + self.tag['href'])

    def get_file_stripped(self):
        if self.isDocument():
            # strip all tags from the xhtml
            xhtml = self.get_file()
            tree = etree.fromstring(xhtml)            
            return tree.xpath("string()")
        else:
            raise Exception("Element is not an XHTML document")



