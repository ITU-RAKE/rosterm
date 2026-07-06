#!/usr/bin/env python3
"""
Setup script for ROSTerm
"""
from setuptools import setup, find_packages
import os

# Read README for long description
def read_long_description():
    if os.path.exists('README.md'):
        with open('README.md', 'r', encoding='utf-8') as f:
            return f.read()
    return ''

setup(
    name='ros2term',
    version='1.0.0',
    description='Clean terminal application for ROS2 developers',
    long_description=read_long_description(),
    long_description_content_type='text/markdown',
    author='ROS2 Term Team',
    author_email='',
    url='https://github.com/yourusername/ros2term',
    license='MIT',
    
    # Package configuration
    packages=find_packages(),
    include_package_data=True,
    
    # Python version requirement
    python_requires='>=3.8',
    
    # Dependencies
    install_requires=[
        'PyQt6>=6.4.0',
        'PyQt6-sip>=13.4.0',
    ],
    
    # Entry point for the application
    entry_points={
        'console_scripts': [
            'ros2term=main:main',
        ],
        'gui_scripts': [
            'ros2term-gui=main:main',
        ],
    },
    
    # Package data
    package_data={
        '': ['*.png', '*.svg', '*.ico'],
    },
    
    # Classifiers
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Developers',
        'License :: OSI Approved :: MIT License',
        'Operating System :: POSIX :: Linux',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: Software Development',
        'Topic :: Terminals',
    ],
)
