#!/usr/bin/python



import  os, sys
base_dir = os.path.dirname(os.getcwd())
sys.path.append(base_dir)
#sys.path.append(base_dir + '/pstacks')


from epubzilla.epubzilla import Epub


#epub = Epub()

e = Epub.from_file("Manly-DeathValley-images.epub")
    
#print e.metadata.etree()
#print e.metadata[5].tag.attributes
#print e.metadata[5].tag.name
#print e.metadata[5].tag.localname
#print e.metadata[5].tag.namespace
#print e.metadata[5].tag.attributes.get('{%s}%s' %(e.metadata.tag.namespace, 'event'))

#print e.guide.to_string()



epub = Epub()

epub.metadata.add_sub_element("title", text="Hello Dolly")

print epub.spine.to_string()

