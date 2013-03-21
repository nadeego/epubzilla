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

TOC_NSMAP = {'xml': 'http://www.w3.org/XML/1998/namespace'}


class Epub(object):
  
    def __init__(self):
        self.filename = None
        self.mimetype = "application/epub+zip"
        self.container = Container()
        self.toc = Toc()
        self.package = Package()
        #TODO: do something about these lists
        self.parts = []
        self.images = []
        self.css = []
        # Used to keep track of the EPUB contents.
        self.contents = {}
        self._cover = None
    
    def __getattr__(self, name):
        """Allows e.package.manifest to be called as
        e.manifest"""
        
        for element in getattr(self.package, name):
            if element.localname == name:
                return element

    @property
    def full_path(self):
        self.container.full_path

    @full_path.setter
    def full_path(self, full_path):
        self.container.full_path = full_path
    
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
        the text value enclosed by the creator element."""
        
        for item in self.metadata:
            if item.localname == "creator":
                if  'file-as' in item.attributes:
                    return item.attributes['file-as']
                else:
                    return item.text
     
    @property
    def cover(self):
    # TODO: This is confusing. Should it return an image iostream, the
    # metdata element, or the manifest element?
        if self._cover:
            return self._cover       
        for element in self.metadata:
            if element.localname == 'meta' and 'name' in element.attributes:
                #TODO: test that including namespaces in the key didn't break this
                if element.attributes['name'] == 'cover':
                    self._cover = self.manifest.getElementById(element.attributes['content'])
                    return self._cover
        return None

    def add_part(self, filename, html):
        """Adds a part to the curren EPUB. This is usually a htm/html file.
        The filename should content a relative path."""
        # TODO: raise an exception if it's not html
        self.contents[self.path_to_contents + "/" + filename] = html
        
    def add_image(self, filename, image_buffer):
        # TODO: raise an exception if we can't establish
        # the image / mimetype
        self.contents[self.path_to_contents + "/" + filename] = image_buffer
       
    def add_css(self, filename, css):
        """Adds a part to the curren EPUB. This is usually a htm/html file.
        The filename should content a relative path."""
        
        self.contents[self.path_to_contents + "/" + filename] = css

    def get_file(self, relative_file_path):   
        """ Returns the file from the zip archive we just imported
        """
        if self.contents:
            return self.contents[self.path_to_contents 
                                 + "/"
                                 + relative_file_path]
        else:
            #TODO: this should be able to get a document we've added
            # whether it's in the zip archive we just imported
            # or our data structure
            raise Exception("[%s] does not exist in\
                             the contents of this EPUB." %relative_file_path)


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
            # loads every file into our contents dict
            # key'd on the filename
            for filename in archive.namelist():
                self.contents[filename] = archive.read(filename)
        except Exception:
            print 'Could not open zipfile "%s" \n' %self.filename

        # parse container.xml for full path to content.opf file
        container_xml = self.contents[PATH_TO_CONTAINER_XML]
        container_xml_tree = etree.fromstring(container_xml)
        path_to_opf = container_xml_tree.xpath('n:rootfiles/n:rootfile/@full-path',
                                             namespaces=CONTAINER_NSMAP)[0]

        # Set the base directory to the content files in
        # the archive. We need this to read the individual files
        # later. (for example, images, documents, css, etc.)
        self.full_path = os.path.dirname(path_to_opf)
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
                         'sub_element_xpath': "./*"},
                        {'name': 'manifest',
                         'class': Manifest,
                         'element_xpath': '/opf:package/opf:manifest',
                         'sub_element_xpath': 'opf:item'},
                        {'name': 'spine',
                         'class': Spine,
                         'element_xpath': '/opf:package/opf:spine',
                         'sub_element_xpath': 'opf:itemref'},
                        {'name': 'guide',   
                         'class': Guide,
                         'element_xpath': '/opf:package/opf:guide',
                         'sub_element_xpath': 'opf:reference',
                         'optional': True}]
   

        tree = etree.fromstring(self.contents[path_to_opf])
        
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
            element.attributes = element_tree.attrib
            element.name = etree.QName(element_tree).localname
            element.namespace = etree.QName(element_tree).namespace
            element.text = element_tree.text
           
            if 'sub_element_xpath' in element_type:
                sub_element_tree = element_tree.xpath(element_type['sub_element_xpath'], namespaces=PACKAGE_NSMAP)
                for k in sub_element_tree:
                    sub_element = Element()
                    sub_element.attributes = k.attrib
                    sub_element.text = k.text
                    sub_element.name = etree.QName(k.tag).localname
                    sub_element.namespace = etree.QName(k.tag).namespace                              
                    element.add_sub_element(sub_element)
                   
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
            self.parts.append(self.manifest.getElementById(itemref.attributes['idref']))

        return self    


    def make(self):
        # write mimetype file
        # write container.xml
        # write content.opf
        # write manifest
        # write spine
        # write guide
        # add contents
        # create archive
        
        pass





class Element(object):
    def __init__(self, parent=None, name="", namespace="", text="", attributes={}):
        self.parent = parent
        self.name = name
        self.attributes = attributes
        self.text = text 
        self._namespace = namespace
        self._localname

    @property
    def name(self):
        return '{%s}%s' %(self.namespace, self.localname)
    
    @name.setter
    def name(self, name):
        if '}' in name:
            ns, ln = name.split('}') 
            self.namespace = ns
            self._localname = ln
        else:
            self._localname = name

    @property
    def localname(self):
        return self._localname

    @property
    def namespace(self):
        if self._namespace:
            return self._namespace
        if self.parent:
            return self.parent.namespace
        return ""

    @namespace.setter
    def namespace(self, namespace):
        self._namespace = namespace

    def __repr__(self):
        return "class <Epub.Element>"
    
    def _xml_tree(self, root = None, tree = None):
        """Creates an lxml etree structure
           Returns both the etree and the root"""
        if tree and root != None:
            subelement = tree.SubElement(root, self.name, attrib=self.attributes)
            subelement.text = self.text
        else:
            root = etree.Element(self.localname, nsmap=PACKAGE_NSMAP)
            for key, value in self.attributes.iteritems():
                root.set(key, value)            
                root.text = self.text
            return (etree, root)

    def isImage(self):
        return 0 in [x.find('image') for x in self.attributes.values()]
    
    def isDocument(self):
        return 0 in [x.find('application/xhtml+xml') for x in self.attributes.values()]
    
    def isTOC(self):
        return 0 in [x.find('application/x-dtbncx+xml') for x in self.attributes.values()]

    def isCSS(self):
        return 0 in [x.find('text/css') for x in self.attributes.values()]
    
    def to_string(self):
        etree, root = self._xml_tree()
        return etree.tostring(root, pretty_print=True)


class CompositeElement(Element):
    
    def __init__(self, *args, **kwargs):
        super(CompositeElement, self).__init__(*args, **kwargs)
        self._nsmap = None
        self.list = []

    def __repr__(self):
        return "class <Epub.CompositeElement>"
    
    def add_sub_element(self, sub_element):
        """ Create an appropriate subelement and append it to this
        CompositeElement's list """
        sub_element.parent = self
        self.list.append(sub_element)
        return sub_element

    @property
    def nsmap(self):
        if self._nsmap:
            return self._nsmap
        else:
            if self.parent:
                return self.parent.nsmap
        return self._nsmap

    @nsmap.setter
    def nsmap(self, nsmap):
        self._nsmap = nsmap

    def __len__(self):
        return len(self.list)

    def __getitem__(self, index):
        return self.list[index]

    def __setitem__(self, index, value):
        """ only use when explicitly setting a member of its list element"""
        self.list[index] = value    

    def __getattr__(self, name):
        """If there is more than one element with the same name, 
        this returns them as a list of elements"""
        
        newlist = []
        for element in self.list:
            if element.localname == name:
                newlist.append(element)
        return newlist


    def _xml_tree(self, root = None, tree = None):
        """Creates an lxml etree structure. If there are child elements,
        it will add them to the tree. Returns both the etree and the root"""
        
        #TODO: do I include the xml declaration?
        #  xml_declaration=True
        
        if tree and root != None:
            subelement = tree.SubElement(root, self.name, attrib=self.attributes)
            subelement.text = self.text
            for child in self.list:
                child._xml_tree(root = subelement, tree = tree)
        else:           
            root = etree.Element(self.localname, nsmap=self.nsmap)
            # set default namespace
            if self.namespace:
                root.set("xmlns", self.namespace)
            for key, value in self.attributes.iteritems():
                root.set(key, value)
                root.text = self.text
            for subelement in self.list:
                subelement._xml_tree(root = root, tree = etree)

            return (etree, root)


class Package(CompositeElement):
    """A class representing the package XHTML element found in the contents.opf
    file of an epub
    """    
        
    def __init__(self):
        super(Package, self).__init__()
        self.name = "package"
        self.attributes = {u"version": "2.0",
                           u"unique-identifier" : "id"}
        self.nsmap = PACKAGE_NSMAP

        # default XML namespace for children of the package element
        self.namespace = PACKAGE_NSMAP['opf']
        self.add_sub_element(MetaData())
        self.add_sub_element(Manifest())
        self.add_sub_element(Spine())
        self.add_sub_element(Guide())
                    
    def __repr__(self):
        return "class <Epub.Package>"
    
    
    def to_string(self):
        """This adds the xml and content type declaration to the string output.
        This is only done for the package element, because it's the actual root
        element in the container.opf file."""
        
        etree, root = self._xml_tree()
        return etree.tostring(root, 
                              pretty_print=True, 
                              xml_declaration=True, 
                              encoding="utf-8")


class MetaData(CompositeElement):
    """A class representing the metadata XHTML element found in the contents.opf
    file of an epub
    """

    dublin_core_elements = {'title':(),
             'creator': ('role'),
             'subject':(),
             'description':(),
             'publisher':(),
             'contributor':(),
             'date':('event'),
             'type':(),
             'format':(),
             'identifier':('scheme'),
             'source':(),
             'language':(),
             'relation':(),
             'coverage':(),
             'rights':()}

    
    def __init__(self):
        super(MetaData, self).__init__()
        self.name = "metadata"

    def __repr__(self):
        return "class <Epub.MetaData>"

    def add_sub_element(self, sub_element):
        """ Create an appropriate subelement and append it to this
        CompositeElement's list. Returns the element just created. """

        if sub_element.localname in MetaData.dublin_core_elements\
            and PACKAGE_NSMAP['dc'] != sub_element.namespace :
            # Correct an improperly defined namespace
            # TODO: this code belongs in a suite of element
            # value validators, not here
                sub_element.namespace = PACKAGE_NSMAP['dc']

        super(MetaData, self).add_sub_element(sub_element)


        
    #TODO: test if this still works
    def get(self, element_name):
        for element in self.list:
            if element_name == element.localname:
                return element.text


class Manifest(CompositeElement):
    """A class representing the manifest XHTML element found in the contents.opf
    file of an epub
    """
    
    def __init__(self):
        super(Manifest, self).__init__()
        self.name = "manifest"

    def __repr__(self):
        return "class <Epub.Manifest>"

    def getElementById(self, element_id):
        for tag in self.list:
            if tag.attributes['id'] == element_id:    
                return tag
        raise Exception("Could not find element with id=%s in the manifest" %element_id)


class Spine(CompositeElement):
    """A class representing the spine XHTML element found in the contents.opf
    file of an epub
    """
    
    def __init__(self):
        super(Spine, self).__init__()
        self.name = "spine"
        #TODO: what does this do?
        self.manifest = None
        
    def __repr__(self):
        return "class <Epub.Spine>"
    
    def get_manifest_element(self, element):
        for item in self.manifest:
            if element.attributes['idref'] == item.attributes['id']:
                return item
        return None
    

class Guide(CompositeElement):
    """A class representing the guide XHTML element found in the contents.opf
    file of an epub
    """ 
       
    def __init__(self):
        super(Guide, self).__init__()
        self.name = "guide"
  
    def __repr__(self):
        return "class <Epub.Guide>"
    

class Container(CompositeElement):
    """A class representing the container.xml file""" 
       
    def __init__(self, full_path="contents"):
        super(Container, self).__init__()
        self.name = "container"
        self.nsmap = CONTAINER_NSMAP
        self._full_path = full_path
        self.rebuild_xml()

    @property
    def full_path(self):
        return self._full_path

    @full_path.setter
    def full_path(self, full_path):
        # Each time the full_path is changed, rebuild the container
        self._full_path = full_path
        self.rebuild_xml()
    
    
    def rebuild_xml(self):
        #remove all sub_elements
        self.list = []
        # readd them from scratch with new full_path
        rootfiles = self.add_sub_element(CompositeElement(name="rootfiles"))
        rootfiles.add_sub_element(Element(
                            name="rootfile",
                            attributes={"media-type": "application/oebps-package+xml",
                                        "full-path" : self.full_path
                                        }))
   
    def __repr__(self):
        return "class <Epub.Container>"


class Toc(CompositeElement):
    """A class representing the container.xml file""" 
       
    def __init__(self, full_path="contents"):
        super(Toc, self).__init__()
        self.name = "ncx"
        self.nsmap = TOC_NSMAP
        # set default namespace
        self.namespace = "http://www.daisy.org/z3986/2005/ncx/"
        self.attributes = {"version": "2005-1",
                           "{%s}%s" %(self.nsmap['xml'], 'lang'): "en"}
    
    def _rebuild_xml(self):
        #remove all sub_elements
        self.list = []
        # readd them from scratch with new full_path
        #rootfiles = self.add_sub_element(CompositeElement(name="rootfiles"))
        #rootfiles.add_sub_element(Element(
        #                    name="rootfile",
        #                    attributes={"media-type": "application/oebps-package+xml",
        #                                "full-path" : self.full_path
        #                                }))
   
    def __repr__(self):
        return "class <Epub.Toc>"








