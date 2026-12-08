#!/usr/bin/env python
import os
import sys
from setuptools import setup, find_packages

if sys.version_info < (3, 7):
    sys.exit('thefuck requires Python 3.7 or later ({}.{} detected).'
             .format(*sys.version_info[:2]))

here = os.path.abspath(os.path.dirname(__file__))
with open(os.path.join(here, 'README.md'), encoding='utf-8') as readme:
    long_description = readme.read()

VERSION = '3.33'

install_requires = ['psutil', 'colorama', 'six', 'decorator', 'pyte']

entry_points = {'console_scripts': [
    'thefuck = thefuck.entrypoints.main:main']}

# On Windows the alias (`fuck` or any word you choose) is created by
# `thefuck --setup`, a `fuck.exe` here would shadow the `fuck.cmd` wrapper.
if sys.platform != 'win32':
    entry_points['console_scripts'].append(
        'fuck = thefuck.entrypoints.not_configured:main')

setup(name='thefuck',
      version=VERSION,
      description="Magnificent app which corrects your previous console command",
      long_description=long_description,
      long_description_content_type='text/markdown',
      author='Vladimir Iakovlev',
      author_email='nvbn.rm@gmail.com',
      url='https://github.com/Gabriele1807/thefuck',
      license='MIT',
      packages=find_packages(exclude=['ez_setup', 'examples',
                                      'tests', 'tests.*', 'release']),
      include_package_data=True,
      zip_safe=False,
      python_requires='>=3.7',
      install_requires=install_requires,
      entry_points=entry_points,
      classifiers=[
          'Environment :: Console',
          'License :: OSI Approved :: MIT License',
          'Operating System :: MacOS',
          'Operating System :: Microsoft :: Windows',
          'Operating System :: POSIX',
          'Programming Language :: Python :: 3',
          'Topic :: System :: Shells',
          'Topic :: Utilities'])
