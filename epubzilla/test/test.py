#!/usr/bin/python


from bs4 import BeautifulSoup
import  os, sys
base_dir = os.path.dirname(os.getcwd())
sys.path.append(base_dir)
#sys.path.append(base_dir + '/pstacks')
import zipfile

from epubzilla.epubzilla import Epub

#epub = Epub()

epub = Epub.from_file("Joyce-Ulysses.epub")
    
#print e.metadata.etree()

#e.make('our_first.epub')

print epub

#zip = zipfile.ZipFile("Manly-DeathValley-images.epub")


for order, part in enumerate(epub.manifest.parts):
  # grab the body text.        
  soup = BeautifulSoup(epub.files.get(part['href']), 'html.parser')
  # find all the old href values for images in the original text
  print soup


#for filename in zip.namelist():
#    print filename

#print e.metadata.identifier[0].text
#print e.toc.to_string()
#print e.spine.to_string()



#print e.toc.to_string()

#print e.get_file(e.parts[1].attributes['href'])
