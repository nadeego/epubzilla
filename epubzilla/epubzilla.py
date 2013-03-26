#!/usr/bin/python

"""epubzilla.py: a python library for creating, editing and extracting data from EPUB files
__author__: "Nicholas O'Deegan"
__license__: "GPLv3"
__email__: "odeegan@gmail.com"
"""
__version__= '0.2.0'



# used to parse and generate xml
from lxml import etree
import os.path
import zipfile
# used to generate a unique id when generating an EPUB
import uuid
# used to parse html to add anchor tags and generate the table of contents
from bs4 import BeautifulSoup



PATH_TO_CONTAINER_XML = "META-INF/container.xml"

CONTAINER_NSMAP = {'n':'urn:oasis:names:tc:opendocument:xmlns:container'}

PACKAGE_NSMAP =   {'opf':'http://www.idpf.org/2007/opf',
                   'dc':'http://purl.org/dc/elements/1.1/',
                   'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
                   'dcterms': 'http://purl.org/dc/terms/'}

TOC_NSMAP =       {'xml': 'http://www.w3.org/XML/1998/namespace',
                   'ncx': 'http://www.daisy.org/z3986/2005/ncx/'}


class Epub(object):
  
    def __init__(self):
        self.filename = None
        self.mimetype = "application/epub+zip"
        self.container = Container()
        self.package = Package()
        self.toc = Toc(self)
        # Used to keep track of the EPUB contents.
        self.contents = {}
    
    @property
    def metadata(self):
        return self.package.metadata

    @property
    def manifest(self):
        return self.package.manifest
    
    @property
    def spine(self):
        return self.package.spine
    
    @property
    def guide(self):
        return self.package.guide
 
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
        for element in self.metadata:
            if element.localname == 'meta' and 'name' in element.attributes:
                #TODO: test that including namespaces in the key didn't break this
                if element.attributes['name'] == 'cover':
                    return self.manifest.get_element_by_id(element.attributes['content'])
        return None

    @property
    def full_path(self):
        return self.container.full_path

    @full_path.setter
    def full_path(self, full_path):
        self.container.full_path = full_path

    #TODO: pstacks expects an element, not a file
    # also, the parts needs to return the documents in the right order
    # so we can generate the TOC correctly
    @property
    def parts(self):
        """Gets the htm/html document order from the spine, then returns a
        list of the corresponding manifest elements."""
        
        parts = []
       
        for itemref in self.spine.list:
            element = self.manifest.get_element_by_id(itemref.attributes['idref'])
            parts.append(element)
        return parts
    
    @property
    def images(self):
        """Returns a sorted list (based on the href value) of image 
        mainfest elements"""

        images = []
        for element in self.manifest.list:
            if element.is_image():
                images.append(element)
        sorted(images, key=lambda element: element.attributes['href'])

        return images
    
    @property
    def css(self):
        """Returns a sorted list (based on the href value) of css 
        manifest elements"""

        css = []
        for element in self.manifest.list:
            if element.is_css():
                css.append(element)
        sorted(css, key=lambda element: element.attributes['href'])
        return css

    
    def add_part(self, relative_file_path, html):
        # TODO: raise an exception if it's not html
        # add item to manifest
        self.manifest.add_item(relative_file_path)
        # generate key for content dict based on the path to the file
        contents_key = self.full_path + "/" + relative_file_path
        # add the file to the epub contents dict
        self.set_file(contents_key, html)
        # add a reference to manifest item we just created to the spine
        idref = str(len(self.manifest.list) - 1)
        self.spine.add_itemref(idref)
        # update the table of contents
        self.toc.update()
        
        
    def add_image(self, relative_file_path, image_buffer):
        # TODO: raise an exception if we can't establish
        # the image / mimetype
        self.manifest.add_item(relative_file_path)
        contents_key = self.full_path + "/" + relative_file_path
        self.set_file(contents_key, image_buffer)

       
    def add_css(self, relative_file_path, css):

        self.manifest.add_item(relative_file_path)      
        contents_key = self.full_path + "/" + relative_file_path
        self.set_file(contents_key, css)

    def set_file(self, file_path, text):
        """Sets the text of the file in the contents dict"""
        self.contents[file_path] = text 

    def get_file(self, file_path):   
        """ Returns the file from the zip archive we just imported."""
        if self.contents:
            return self.contents[file_path]
        else:
            #TODO: this should be able to get a document we've added
            # whether it's in the zip archive we just imported
            # or our data structure
            raise Exception("[%s] does not exist in\
                             the contents of this EPUB." 
                             %file_path)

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
                    print "%s not found in element_map" %element_type
            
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
                   
            # TODO: remove this code entirely
            # We shouldn't be passing around the entire epub unless we have to.
            # If we just created the spine element, we need to pass it
            # a reference to the manifest. This will enable the spine element to access
            # manifeset elements directly
            # note: this assumes the manifest element has alreay been created
            #  if element_type['name'] == 'spine':
            #    self.spine.manifest = self.manifest

        return self    


    def make(self, filename):
        # write mimetype file
        self.set_file('mimetype', self.mimetype)       
        # write container.xml
        self.set_file(PATH_TO_CONTAINER_XML, 
                      self.container.to_string(xml_declaration=True))
        # write content.opf
        self.set_file('%s/%s' %(self.full_path, 'content.opf'), 
                      self.package.to_string(xml_declaration=True))

        # recreate the table of contents
        self.toc.build()
        self.set_file('%s/%s' %(self.full_path, 'toc.ncx'), 
                      self.toc.to_string(xml_declaration=True))


        # create archive
        with zipfile.ZipFile(filename, 'w') as zip:
            # mimetype has to be the first file written
            zip.writestr('mimetype', self.contents['mimetype'])
            for epub_file_path, contents in self.contents.iteritems():
                if epub_file_path != 'mimetype':
                    zip.writestr(epub_file_path, contents)

       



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
        if self.namespace:
            return '{%s}%s' %(self.namespace, self.localname)
        else:
            return self.localname
    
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
            root = etree.Element(self.localname,
                                 attrib=self.attributes, 
                                 # every sub_element should not get this nsmap
                                 # nsmap=PACKAGE_NSMAP
                                )
            
            root.text = self.text
            return (etree, root)

    def is_image(self):
        return 0 in [x.find('image') for x in self.attributes.values()]
    
    def is_part(self):
        return 0 in [x.find('application/xhtml+xml') for x in self.attributes.values()]
    
    def is_toc(self):
        return 0 in [x.find('application/x-dtbncx+xml') for x in self.attributes.values()]

    def is_css(self):
        return 0 in [x.find('text/css') for x in self.attributes.values()]
    
    def to_string(self, xml_declaration=False, encoding="utf-8"):
        etree, root = self._xml_tree()
        return etree.tostring(root, 
                              xml_declaration=xml_declaration,
                              encoding=encoding,
                              pretty_print=True)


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
        return [element for element in self.list if element.localname == name]



    def _xml_tree(self, root = None, tree = None):
        """Creates an lxml etree structure. If there are child elements,
        it will add them to the tree. Returns both the etree and the root"""
        
        if tree and root != None:
            subelement = tree.SubElement(root, self.name, attrib=self.attributes)
            subelement.text = self.text
            for child in self.list:
                child._xml_tree(root = subelement, tree = tree)
        else:           
            root = etree.Element(self.localname,
                                 nsmap=self.nsmap,
                                 attrib=self.attributes)
            root.text = self.text
            # set default namespace
            if self.namespace:
                root.set("xmlns", self.namespace)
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
        # default XML namespace for children of the package element
        self.namespace = PACKAGE_NSMAP['opf']
        self.nsmap = PACKAGE_NSMAP

        self.metadata = MetaData()
        self.manifest = Manifest()
        self.spine = Spine()
        self.guide = Guide()
        self.add_sub_element(self.metadata)
        self.add_sub_element(self.manifest)
        self.add_sub_element(self.spine)
        self.add_sub_element(self.guide)
                    
    def __repr__(self):
        return "class <Epub.Package>"
    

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
    MEDIA_TYPES = {'htm'    :'application/xhtml+xml',
                   'html'   :'application/xhtml+xml',
                   'jpg'    :'image/jpg',
                   'png'    :'image/png',
                   'css'    :'text/css',
                   'ncx'    :'application/x-dtbncx+xml',
                   }
    
    
    def __init__(self):
        super(Manifest, self).__init__()
        self.name = "manifest"

    def __repr__(self):
        return "class <Epub.Manifest>"

    
    def add_item(self, href):
        try:
            suffix = href.split('.')[1]
        except IndexError:
            print '%s is an invalid filename' %href
        if not suffix in Manifest.MEDIA_TYPES:
            raise Exception('%s is not a supported file type' %suffix)
                       
        self.add_sub_element(Element(
                             name='item',
                             attributes={'media-type': Manifest.MEDIA_TYPES[suffix],
                                        'href' : href,
                                        'id': str(len(self.list))}))        


    def get_element_by_id(self, element_id):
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
        
    def __repr__(self):
        return "class <Epub.Spine>"

 
    def add_itemref(self, idref):
        self.add_sub_element(Element(
                             name='itemref',
                             attributes={'linear': 'yes',
                                         'idref': idref}))  
 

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
        self.namespace = CONTAINER_NSMAP['n']
        self.nsmap = CONTAINER_NSMAP
        self.attributes = {'version': '1.0'}
        self._full_path = full_path
        self._build_xml()

    @property
    def full_path(self):
        return self._full_path

    @full_path.setter
    def full_path(self, full_path):
        # Each time the full_path is changed, rebuild the container
        self._full_path = full_path
        self._build_xml()
    
    
    def _build_xml(self):
        #remove all sub_elements
        self.list = []
        # readd them from scratch with new full_path
        rootfiles = self.add_sub_element(CompositeElement(name="rootfiles"))
        rootfiles.add_sub_element(Element(
                            name="rootfile",
                            attributes={"media-type": "application/oebps-package+xml",
                                        "full-path" : self.full_path + '/content.opf'
                                        }))
   
    def __repr__(self):
        return "class <Epub.Container>"


class Toc(CompositeElement):
    """A class representing the container.xml file. It expects an instance
    of the epub in order to generate the table of contents"""
       
    def __init__(self, epub, depth=2):
        super(Toc, self).__init__()
        self.epub = epub
        self.name = "ncx"
        #self.nsmap = TOC_NSMAP
        # set default namespace
        #self.namespace = "http://www.daisy.org/z3986/2005/ncx/"
        self.attributes = {"xmlns": TOC_NSMAP['ncx'],
                           "version": "2005-1",
                           "{%s}%s" %(TOC_NSMAP['xml'], 'lang'): "en"}
        self.depth = 1
    
    
    
    def build(self):
        # remove all the child elements and start fresh
        self.list = []
        self._build_head()
        self._build_doc_title()
        self._build_navmap()

    
    def _build_head(self):
        self.head = self.add_sub_element(CompositeElement(name="head"))
        self.head.add_sub_element(
                    Element(name="meta",
                            attributes={
                                "name": "dtb:depth",
                                 "content": str(self.depth)
                                 }))
        self.head.add_sub_element(
                    Element(name="meta",
                            attributes={
                                "name": "dtb:generator",
                                 "content": "Epubzilla %s" %__version__
                                 }))
        self.head.add_sub_element(
                    Element(name="meta",
                            attributes={
                                "name": "dtb:totalPageCount",
                                 "content": "0"
                                 }))
        self.head.add_sub_element(
                    Element(name="meta",
                            attributes={
                                "name": "dtb:maxPageNumber",
                                "content": "0"
                                }))
        
        self.head.add_sub_element(
                    Element(name="meta",
                            attributes={
                                 "name": "dtb:uid",
                                 # This is the epub's unique identifier. 
                                 # epub.metadata.identifier returns a list because,
                                 # most metadata elements can appear multiple times.
                                 # identifier is an exception, so we're safe always 
                                 # taking the first element.
                                 # TODO: need to add a method to create the
                                 # metadata identifier 
                                 "content": self.epub.metadata.identifier[0].text
                                  }))


    def _build_doc_title(self):
        doc_title = self.add_sub_element(CompositeElement(name="docTitle"))
        doc_title_text = doc_title.add_sub_element(Element(name="text"))
        doc_title_text.text = self.epub.title

    
    def _build_navmap(self):
        self.navmap = self.add_sub_element(CompositeElement(name="navMap"))
        all_headers = []
        header_name_set = set()
        # parse the text parts for header tags
        header_id = 0
        for part in self.epub.parts:
            path_to_file = part.attributes['href']
            soup = BeautifulSoup(self.epub.get_file(self.epub.full_path + "/" + path_to_file))
            headers = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5'])
            for header_tag in headers:
                header_name_set.add(header_tag.name)
                header_tag['id'] = header_id
                self.epub.set_file(self.epub.full_path + "/" + path_to_file,
                                   str(soup))
                all_headers.append((header_tag, path_to_file))
                header_id = header_id + 1
        header_name_list = sorted(list(header_name_set))
        header_name_list = header_name_list[:self.depth]
        toc_header_tuples = [htuple for htuple in all_headers if htuple[0].name in header_name_list]


        for t in toc_header_tuples:
            self._add_navpoint(t[0].text, t[1])

    def _add_navpoint(self, text, header_id):
        navpoint = CompositeElement(name='navPoint',
                                    attributes={"id" : str(len(self.navmap.list))})
        navlabel = CompositeElement(name='navLabel')
        navlabel_text = Element(name='text', text = text)
        content = Element(name='content',
                          attributes={'src' : header_id})
        
        self.navmap.add_sub_element(navpoint)
        navpoint.add_sub_element(navlabel)
        navlabel.add_sub_element(navlabel_text)
        navpoint.add_sub_element(content)

    def __repr__(self):
        return "class <Epub.Toc>"








