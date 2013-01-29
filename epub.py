#!/usr/bin/python
'''
Created on Jan 15, 2013

@author: odeegan
'''


from lxml import etree
import os.path
import zipfile



PATH_TO_CONTAINER_XML = "META-INF/container.xml"


XML_NAMESPACES = {
    'n':'urn:oasis:names:tc:opendocument:xmlns:container',
    'opf':'http://www.idpf.org/2007/opf',
    'dc':'http://purl.org/dc/elements/1.1/'}


class Epub(object):
  
    def __init__(self):
        self.filename = None
        self.package = Package()
        self.metadata = MetaData()
        self.manifest = Manifest()
        self.spine = Spine()
        self.guide = Guide()
        self.chapters = []
        self.images = []
        self.css = []
   
    @property
    def title(self):
        return self.metadata.get('title')
   
        
    @staticmethod
    def fromFile(epub_file):
        """Creates an instance of Epub from an epub file
           Accepts epub_file as the fullpath to file or a file object 
        """
        self = Epub()

        #TODO: zipfile.ZipFile accepts a file or a fileobject.
        # That seems ambiguous. We should probably create a 
        # separate method to create an EPUB from a file object to be more
        # clear.
         
        if (isinstance(epub_file, file)):
            self.filename = file.name
            
        if (isinstance(epub_file, str)):
            self.filename = epub_file

        try:
            archive = zipfile.ZipFile(epub_file)
        except Exception as e:
            print 'Could not open zipfile "%s" \n' %self.filename
            print e

        # parse container.xml for full path to content.opf file
        container_xml = archive.read(PATH_TO_CONTAINER_XML)
        container_xml_tree = etree.fromstring(container_xml)
        fullpath = container_xml_tree.xpath('n:rootfiles/n:rootfile/@full-path',
                                             namespaces=XML_NAMESPACES)[0]


        element_map = [ {'name': 'package', 
                         'class': Package,
                         'element': '/opf:package'},
                        {'name': 'metadata',
                         'class': MetaData,
                         'element': '/opf:package/opf:metadata',
                         'sub_class': Element,
                         'sub_element': 'dc:*|meta'},
                        {'name': 'manifest',
                         'class': Manifest,
                         'element': '/opf:package/opf:manifest',
                         'sub_class': ManifestElement,
                         'sub_element': 'opf:item'},
                        {'name': 'spine',
                         'class': Spine,
                         'element': '/opf:package/opf:spine',
                         'sub_class': Element,
                         'sub_element': 'opf:itemref'},
                        {'name': 'guide',   
                         'class': Guide,
                         'element': '/opf:package/opf:guide',
                         'sub_class': Element,
                         'sub_element': 'opf:reference'}]
   

        tree = etree.fromstring(archive.read(fullpath))
        for i in element_map:
            xpath_element = tree.xpath(i['element'], namespaces=XML_NAMESPACES)[0]
            class_attr = i['class']()
            class_attr.as_xhtml = etree.tostring(xpath_element)
            # Step through the attrib dict and replace each key with its localname version
            # i.e. if the key is '{namespace}event', replace it with 'event'.
            # We already know the appropriate namespace for each element, so this should be OK
            class_attr.attributes = { etree.QName(key).localname: value for key,value in xpath_element.attrib.iteritems() }
            class_attr.tag.localname = etree.QName(xpath_element).localname
            class_attr.tag.namespace = etree.QName(xpath_element).namespace
            class_attr.text = xpath_element.text
            
            
            if 'sub_element' in i:
                xpath_element_items = xpath_element.xpath(i['sub_element'], namespaces=XML_NAMESPACES)
                for k in xpath_element_items:
                    class_attr_item = i['sub_class']()
                    class_attr_item.as_xhtml = etree.tostring(k)
                    class_attr_item.attributes = { etree.QName(key).localname: value for key,value in k.attrib.iteritems() }
                    class_attr_item.tag.localname = etree.QName(k.tag).localname
                    class_attr_item.tag.namespace = etree.QName(k.tag).namespace
                    class_attr_item.text = k.text
                    class_attr.append(class_attr_item)

                    # if we just created a ManifestElement, we need to additionally
                    # pass it a reference to the epub archive and the dirname
                    # contained in the fullpath in order for it to access the files
                    # it points to

                    if type(class_attr_item) == ManifestElement:
                        class_attr_item.basedir = os.path.dirname(fullpath)
                        class_attr_item.archive = archive

            setattr(self, i['name'], class_attr)


        # read in the items from the manifest      
        self.chapters=[]
        self.images=[]
        self.css=[]
        
        for element in self.manifest.list:
            if element.isDocument():
                pass
                # locate the id
                # if the id is in the spine
                # save the text and it's position number
            
            if element.isImage():
                pass
            if element.isCSS():
                pass
            if element.isTOC():
                pass
    
        
        
              
        #for itemref in self.spine.list:
        #    element = self.manifest.getElementById(itemref.attributes['idref'])
        #    # read in the chapter text
        #    xhtml = archive.read(os.path.dirname(fullpath_to_content_opf) 
        #                       + "/" 
        #                       + element.attributes['href'])
            # strip all tags from the xhtml
        #    tree = etree.fromstring(xhtml)            
        #    self.chapters.append({'xhtml': xhtml,
        #                          'stripped': tree.xpath("string()")}) 
        
        
        return self    



class Element(object):
    
    def __init__(self):
        self.as_xhtml = ""
        self.tag = Tag()
        self.text = ""
        self.attributes = {}
           

class ManifestElement(Element):
    """A class representing the 'item' XHTML element in an epub manifest.
    """

    def __init__(self):
        """
        ManifestElement constructor
    
        @data_member archive: an instance of the epub archive as returned by
        zipfile.Zipfile(file.epub). 
    
        @data_member dirname: dirname contained in the epub's fullpath 
        attribute found in the container.xml file. The fullpath is the path
        to the epub content.opf file. The cotent.opf file appears to be stored
        in the same location as all files referenced in the epub manifest. 
        """
        super(ManifestElement, self).__init__()
        self.archive = None
        self.basedir = "" 
        
        
    def isImage(self):
        return 0 in [x.find('image') for x in self.attributes.values()]
    
    def isDocument(self):
        return 0 in [x.find('application/xhtml+xml') for x in self.attributes.values()]
    
    def isTOC(self):
        return 0 in [x.find('application/x-dtbncx+xml') for x in self.attributes.values()]

    def isCSS(self):
        return 0 in [x.find('text/css') for x in self.attributes.values()]

    #def __fileStringToImage(self, file_str):
    #    buf = StringIO.StringIO(file_str)
    #    return Image.open(buf)
        
    def get_file(self):   
        """
        @return: the file referenced in the manifest as an str
        """
        
        return self.archive.read(self.basedir 
                                 + "/"
                                 + self.attributes['href'])




    
class Tag(object):
    def __init__(self):
        self.localname = ""
        self.namespace = ""
    
    @property
    def name(self):
        return self.namespace + self.localname


class Package(Element):
    def __init__(self):
        super(Package, self).__init__()

     
class PackageElement(Element):
    def __init__(self):
        super(PackageElement, self).__init__()
        self.list = []
 
    def append(self, i):
        self.list.append(i) 


class MetaData(PackageElement):
    """A class representing the metadata XHTML element found in the contents.opf
    file of an epub
    """    
    def __init__(self):
        super(MetaData, self).__init__()
                
    def get(self, tag):
        for element in self.list:
            if tag == element.tag.localname:
                return element.text


class Spine(PackageElement):
    """A class representing the spine XHTML element found in the contents.opf
    file of an epub
    """
    def __init__(self):
        super(Spine, self).__init__()
        

class Guide(PackageElement):
    """A class representing the guide XHTML element found in the contents.opf
    file of an epub
    """    
    def __init__(self):
        super(Guide, self).__init__()
    

class Manifest(PackageElement):
    """A class representing the manifest XHTML element found in the contents.opf
    file of an epub
    """    
    def __init__(self):
        super(Manifest, self).__init__()


    def getElementById(self, element_id):
        for element in self.list:
            if element.attributes['id'] == element_id:    
                return element
        raise Exception("Could not find element with id=%s in the manifest" %element_id)
            






