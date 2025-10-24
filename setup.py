#!/usr/bin/env python

from distutils.core import setup
import os

# Read the long description from README.txt with proper error handling
long_description = ''
readme_path = 'README.txt'
if os.path.exists(readme_path):
    try:
        with open(readme_path, 'r') as f:
            long_description = f.read()
    except IOError as e:
        print('Warning: Could not read README.txt: %s' % str(e))
else:
    print('Warning: README.txt not found')

setup(
    name='Epubzilla',
    version='0.1.1',
    author='Nicholas O\'Deegan',
    author_email='odeegan@gmail.com',
    packages=['epubzilla', 'epubzilla.test'],
    url='http://epubzilla.odeegan.com',
    license='LICENSE.txt',
    description='a library for extracting data from EPUB files',
    long_description=long_description,
    install_requires='lxml >= 2.3.5',
)
