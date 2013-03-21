#!/usr/bin/python



import  os, sys
base_dir = os.path.dirname(os.getcwd())
sys.path.append(base_dir)
#sys.path.append(base_dir + '/pstacks')
import zipfile

from epubzilla.epubzilla import Epub
from epubzilla.epubzilla import Element

#epub = Epub()

e = Epub.from_file("Manly-DeathValley-images.epub")
    
#print e.metadata.etree()



#epub = Epub()

#zip = zipfile.ZipFile("Manly-DeathValley-images.epub")

#for filename in zip.namelist():
#    print filename

print e.toc.to_string()