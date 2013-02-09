from distutils.core import setup

setup(
    name='EpubTools',
    version='0.1.0',
    author='Nicholas O\'Deegan',
    author_email='odeegan@gmail.com',
    packages=['epubtools', 'epubtools.test'],
    scripts=[],
    url='http://pypi.python.org/pypi/EpubTools/',
    license='LICENSE.txt',
    description='a library for extracting data from EPUB files',
    long_description=open('README.txt').read(),
    install_requires=[
        "lxml >= 2.3.5",
    ],
)
