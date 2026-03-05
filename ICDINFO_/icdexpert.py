import glob
import os
import sys
from copy import copy, deepcopy
from typing import (Any, Dict, FrozenSet, Hashable, Iterator, List, NamedTuple,
                    Optional, Set, Tuple, Union)

import quixote.timer as qtimer
from lxml import etree
from quixote.core import QGraph, QNode, QTunnel, qlog
from quixote.logger import fun_ascii_bloody
from x3 import x3, x3_group, xml2file

from tools import fold_tuplelist, xmlelempuller, xmlpuller


class IcdExpert(QNode):
    def __init__(self, *, icdpath: str):
        super().__init__()
        self.var.icdfolder: str = icdpath
        self.var.icd_name: str = self.var.icdfolder.split(os.sep)[-1]
        self.var.xmllist: List[str] = glob.glob(
            "{}/**/*.xml".format(self.var.icdfolder), recursive=True)
        # expect CCR
        self.qout.hw_type_class_fpath_list: List[Tuple[str, str]] = []
        # CCR is very special equipment with ACS and GPM within it
        self.qout.ccr_fpath_info: Dict[str, List[str]] = {}

    def update(self) -> bool:

        self.qout.hw_type_class_fpath_list, self.qout.ccr_fpath_info = self._hw_type_class_fpath_list(
            self.var.xmllist)
        return True

    def _hw_type_class_fpath_list(self, xmllist: List[str]):
        hw_fpath_list: Iterator[str] = iter(
            fpath for fpath in self.var.xmllist if x3(xmlpuller.get(fpath).getroot()).tag in ["RIU","LRU","CCR"])
        hwclass_fpath_list: Iterator[str] = iter(
            fpath for fpath in self.var.xmllist if x3(xmlpuller.get(fpath).getroot()).tag in ["RIUCLass","LRUClass","ARSClass","ACSClass","GPMClass"])
        hw_fpath_list: Iterator[str] = iter(
            fpath for fpath in self.var.xmllist)
        hwclass_fpath_list: Iterator[str] = iter(
            fpath for fpath in self.var.xmllist)
        ccr_fpath_info: Dict[str, List[str]] = {
            "CCR": [],
            "GPMClass": [],
            "ACSClass": []
        }
        hw_type_class_fpath_list: List[Tuple[str, str, str, str]] = []
        for fpath in hw_fpath_list:
            root = x3(xmlpuller.get(fpath).getroot())
            if root.tag == "CCR":  # CCR (2018-12-19 01:28:35)
                ccr_fpath_info[root.tag].append(fpath)
                continue
            hw_type_class_fpath_list.append(
                (root.attrib("Name"), root.tag, root.attrib("NameDef"), fpath))
        #!for
        hwclass_type_fpath_dict: Dict[str, Tuple[str, str]] = {}
        for fpath in hwclass_fpath_list:
            root = x3(xmlpuller.get(fpath).getroot())
            # CCR (2018-12-19 01:29:57)
            if root.tag in ["GPMClass", "ACSClass"]:
                ccr_fpath_info[root.tag].append(fpath)
                continue
            hwclass_type_fpath_dict[root.attrib("Name")] = (root.tag, fpath)
        #!for
        return [(name, tag, fpath, clsname) + hwclass_type_fpath_dict[clsname] for name, tag, clsname, fpath in hw_type_class_fpath_list], ccr_fpath_info
