#!/usr/bin/python

import ImageFont, Image, ImageDraw 
import os


size = (130,190)             # size of the image to create

im = Image.new('RGB', size) # create the image
draw = ImageDraw.Draw(im)   # create a drawing object that is
                             # used to draw on the new image

draw.rectangle([(0,0),(130,190)], fill=(96,96,96))


text_color = (255,255,255)    # color of our text
text_pos = (30,30) # top-left position of our text
text = "&" # text to draw
# Now, we'll do the drawing: 
font = ImageFont.truetype('/home/odeegan/Documents/GoudyBookletter1911.otf'
			  , 100)
draw.text(text_pos, text, fill=text_color, font=font)
    
del draw # I'm done drawing so I don't need this anymore
    
# We need an HttpResponse object with the correct mimetype
# now, we tell the image to save as a PNG to the 
# provided file-like object
im.save('file.png','PNG')

os.system('gvfs-open file.png')
