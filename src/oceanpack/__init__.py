# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
# Author: Markus Ritschel
# eMail:  git@markusritschel.de
# Date:   2024-06-12
# %%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
#
"""OceanPack — tools for reading, processing, and exporting OceanPack instrument log files."""

from .gridding import OceanPackAccessor

__all__ = ["OceanPackAccessor"]
__version__ = "0.1.0"
