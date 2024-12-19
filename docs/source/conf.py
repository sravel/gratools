#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
# add flag for readthedocs https://docs.readthedocs.io/en/stable/feature-flags.html#available-flags
DONT_OVERWRITE_SPHINX_CONTEXT = 'dont_overwrite_sphinx_context'

#from gratools import __version__ as version
import toml
import sphinx_rtd_theme
from datetime import datetime
import os, sys
sys.path.insert(0, os.path.abspath('../..'))
with open('../../pyproject.toml', 'r') as f:
    conf = toml.load(f)

# The short X.Y version.
version = "0.0.1"
# The full version, including alpha/beta/rc tags
release = "0.0.1"
project = conf['project']['name']
authors = conf['project']['authors']
date = datetime.now()
copyright = "2024-{year}, S Ravel (CIRAD)".format(year=date.timetuple()[0])


# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ['sphinx.ext.intersphinx',
              'sphinx.ext.viewcode',
              'sphinx.ext.autodoc',
              'sphinx_design',
              'sphinx_copybutton',
              'sphinx_rtd_theme',
              'sphinx.ext.napoleon',
              'sphinx_click',
              "click_extra.sphinx",
              'sphinx.ext.graphviz'
              ]

# Options pour autodoc
autodoc_default_options = {
    'members': True,
    'undoc-members': False,  # N'inclut pas les membres non documentés
    'inherited-members': False,  # Exclut les membres hérités
    'show-inheritance': False  # N'affiche pas les informations d'héritage
}

gitlab_url = 'forge.ird.fr'
gitlab_user = 'gratools'
gitlab_repo = 'forge.ird.fr'
gitlab_version = 'main'
display_gitlab = True


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

# Add any paths that contain templates here, relative to this directory.
templates_path = ['_templates']

# The suffix of source filenames.
source_suffix = ['.rst', "md"]

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
exclude_patterns = ['_build']

# The name of the Pygments (syntax highlighting) style to use.
pygments_style = 'native'

master_doc = 'index'

# -- Options for HTML output ----------------------------------------------

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.
html_theme = 'sphinx_rtd_theme'
#html_theme_path = [sphinx_rtd_theme.get_html_theme_path()]


# Theme options are theme-specific and customize the look and feel of a theme
# further.  For a list of options available for each theme, see the
# documentation.
html_theme_options = {
    'analytics_anonymize_ip': False,
    'logo_only': False,
    'prev_next_buttons_location': 'bottom',
    'style_external_links': False,
    'vcs_pageview_mode': '',
    'style_nav_header_background': '#2980B9',
    # Toc options
    'collapse_navigation': False,
    'sticky_navigation': True,
    'navigation_depth': 3,
    'includehidden': False,
    'titles_only': False,
}

# The name for this set of Sphinx documents.  If None, it defaults to
# "<project> v<release> documentation".
html_title = "GraTools"

# A shorter title for the navigation bar.  Default is the same as html_title.
html_short_title = "GraTools"

# The name of an image file (relative to this directory) to place at the top
# of the sidebar.
html_logo = '_static/GraTools_logo.png'

# The name of an image file (within the static path) to use as favicon of the
# docs.  This file should be a Windows icon file (.ico) being 16x16 or 32x32
# pixels large.
html_favicon = '_static/GraTools_logo.png'
global html_context

html_context = {
    "gitlab_host": "forge.ird.fr",
    "display_gitlab": True, # Integrate Gitlab
    "gitlab_user": "diade", # Username
    "gitlab_repo": "gratools", # Repo name
    "gitlab_version": "main", # Version
    "conf_py_path": "/docs/source/", # Path in the checkout to the docs root
}

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ['_static']

# If false, no index is generated.
html_use_index = True

# If true, the index is split into individual pages for each letter.
html_split_index = False

# If true, links to the reST sources are added to the pages.
# html_show_sourcelink = True

# If true, "Created using Sphinx" is shown in the HTML footer. Default is True.
html_show_sphinx = False

# If true, "(C) Copyright ..." is shown in the HTML footer. Default is True.
html_show_copyright = True
