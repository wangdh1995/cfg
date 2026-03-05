import glob
from copy import copy, deepcopy
from typing import Any, Dict, List, Optional, Set, Tuple, Union

import networkx as nx
from lxml import etree
from networkx import DiGraph
from x3 import x3, x3_group

from .ngraph import NetworkGraph
from common.utility  import XmlElemPuller, XmlFilePuller


def view_phygraph(dg: DiGraph, filename: str):
    NetworkGraph.visualize(dg, filename)


class IcdReader:
    """
    Icd File Reader
    """
    file_types = ['SwitchApplication', 'A653ApplicationComponent', 'RIUApplication', 'HostedFunction', 'RIU', 'LRU', 'ARS', 'CCR', 'RemoteGateway','GPNSU',
                  'SwitchApplicationClass', 'A653ApplicationComponentClass', 'RIUApplicationClass', 'HostedFunctionClass', 'RIUClass', 'LRUClass', 'ARSClass', 'ACSClass', 'GPMClass','GPNSUClass']

    def __init__(self, icdfolder: str):
        """
        """
        self._xmlpuller = XmlFilePuller(cachesize=2000)
        self._xmlelempuller = XmlElemPuller(self._xmlpuller, cachesize=8000)

        self._icdfolder: str = icdfolder
        self._xmllist: List[str] = glob.glob(
            "{}/**/*.xml".format(icdfolder), recursive=True)
        self._xmlset: Set[str] = set(self._xmllist)
        self._xmltype_fpathlist_dict: Dict[str, List[str]
                                           ] = self._xmltype_fpathlist_dict_internal(self._xmllist)

        # lazy initialize
        self._clsguid_fpath_dict: Optional[Dict[str, str]] = None
        self._guid_fpath_dict: Optional[Dict[str, str]] = None
        self._physgraph: Optional[nx.DiGraph] = None

    @property
    def xmltype_fpathlist_dict(self):
        return deepcopy(self._xmltype_fpathlist_dict)

    def get(self, fpath: str) -> etree.ElementTree:
        if fpath not in self._xmlset:
            raise IOError("File is not part of ICD! - {}".format(fpath))
        return self._xmlpuller.get(fpath)

    def getelem(self, *args) -> Optional[etree._Element]:
        if len(args) == 2:
            fpath: str = args[0]
            guid: str = args[1]
            if fpath not in self._xmlset:
                raise IOError("File is not part of ICD! - {}".format(fpath))
            return self._xmlelempuller.get(fpath, guid)

        elif len(args) == 1:
            guid: str = args[0]
            if self._guid_fpath_dict is None:
                fpath_list: List[str] = self._xmltype_fpathlist_dict["SwitchApplication"] + \
                    self._xmltype_fpathlist_dict["A653ApplicationComponent"] + \
                    self._xmltype_fpathlist_dict["RIUApplication"] + \
                    self._xmltype_fpathlist_dict["HostedFunction"] + \
                    self._xmltype_fpathlist_dict["RIU"] + \
                    self._xmltype_fpathlist_dict["LRU"] + \
                    self._xmltype_fpathlist_dict["ARS"] + \
                    self._xmltype_fpathlist_dict["CCR"] + \
                    self._xmltype_fpathlist_dict["GPNSU"] + \
                    self._xmltype_fpathlist_dict["RemoteGateway"]
                self._guid_fpath_dict = self._guid_dict(fpath_list)
            if guid not in self._guid_fpath_dict:
                return None
            fpath: str = self._guid_fpath_dict[guid]
            elem = self._xmlelempuller.get(fpath, guid)
            if elem is None:
                raise Exception("IMPROBABLE!")
            return elem

        else:
            raise Exception("ARGUMENT ERROR!")

    def getclselem(self, srcguid) -> Optional[etree._Element]:
        if self._clsguid_fpath_dict is None:
            clsfpath_list: List[str] = self._xmltype_fpathlist_dict["SwitchApplicationClass"] + \
                self._xmltype_fpathlist_dict["A653ApplicationComponentClass"] + \
                self._xmltype_fpathlist_dict["RIUApplicationClass"] + \
                self._xmltype_fpathlist_dict["HostedFunctionClass"] + \
                self._xmltype_fpathlist_dict["RIUClass"] + \
                self._xmltype_fpathlist_dict["LRUClass"] + \
                self._xmltype_fpathlist_dict["ARSClass"] + \
                self._xmltype_fpathlist_dict["ACSClass"] + \
                self._xmltype_fpathlist_dict["GPNSUClass"] + \
                self._xmltype_fpathlist_dict["GPMClass"]
            self._clsguid_fpath_dict = self._guid_dict(clsfpath_list)
        if srcguid not in self._clsguid_fpath_dict:
            return None
        fpath: str = self._clsguid_fpath_dict[srcguid]
        elem = self._xmlelempuller.get(fpath, srcguid)
        if elem is None:
            raise Exception("IMPROBABLE!")
        return elem

    def getphysgraph(self) -> nx.DiGraph:
        if self._physgraph is None:
            self._physgraph = NetworkGraph.build_physgraph(self)
        return self._physgraph

    def _xmltype_fpathlist_dict_internal(self, xmllist: List[str]) -> Dict[str, List[str]]:
        """
        Catagory files by type
        """
        iter_ = iter((self._xmlpuller.get(fpath).getroot().tag, fpath)
                     for fpath in xmllist)
        dict_: Dict[str, List[str]] = {}
        for tag, fpath in iter_:
            if tag not in dict_:
                dict_[tag] = []
            dict_[tag].append(fpath)
        #!for

        # We can't just quit when there is no files there.... SAD...
        for tag in IcdReader.file_types:
            if tag not in dict_:
                dict_[tag] = []
            #!if
        #!for
        return dict_

    def _guid_dict(self, xmllist: Union[str, List[str]]) -> Dict[str, str]:
        if type(xmllist) == str:
            xmllist = [xmllist]  # type: ignore

        elem_fpath_dict: Dict[str, str] = {}
        for fpath in xmllist:
            for elem in self._xmlpuller.get(fpath).getroot().iter():
                if "Guid" not in elem.attrib:
                    continue
                # only record xml file path
                elem_fpath_dict[elem.attrib["Guid"]] = fpath
        #!
        return elem_fpath_dict


class NetworkTopo:
    def __init__(self, dg: nx.DiGraph):
        self._dg = dg

    def nodes(self) -> Any:
        return self._dg.nodes

    def out_hws(self, hw: str) -> List[str]:
        """
        return hardware lists contains hardware linked to this `hw` and the link direction is
        `hw` ------> hw_)
        since Network is unidirectional graph.
        """
        return list(self._dg.successors(hw))

    def in_hws(self, hw: str) -> List[str]:
        """
        return hardware lists contains hardware linked to this `hw` and the link direction is
        `hw` <------ hw_)
        since Network is unidirectional graph.
        """
        return list(self._dg.predecessors(hw))

    def linkage(self, srchw: str, dsthw: str) -> Dict[str, str]:
        """
        return linkage information between srchw and dsthw
        Notice that linkage here is _direct_ linkage, if there is any other hardware between 
        them please use `hops` instead.
        """
        return self._dg[srchw][dsthw]

    def hw_info(self, hw: str) -> Dict[str, str]:
        """
        return hardware informations
        """
        return self._dg.nodes[hw]

    def hops(self, srchw: str, dsthw: str) -> Tuple[List[str], List[Dict[str, str]]]:
        """
        return hops information between srchw and dsthw
        return list contains
        ( [ hardware0, hardware1, hardware2 ], [ {edge_info0-1}, {edge_info1-2} ] )
        """
        path: List[str] = nx.shortest_path(self._dg, srchw, dsthw)
        pairs = zip(path[0:-1], path[1:])
        hops: List[Dict[str, str]] = []
        for src, dst in pairs:
            hops.append(self._dg[src][dst])
        #!for
        return path, hops

    def all_hops(self, srchw: str, dsthw: str) -> List[Tuple[List[str], List[Dict[str, str]]]]:
        """
        return all hops information between srchw and dsthw
        [ 
          ( [ hardware0, hardware1, hardware2 ], [ {edge_info0-1}, {edge_info1-2} ] )
          ( [ hardware0, hardware3, hardware2 ], [ {edge_info0-3}, {edge_info1-3} ] ) 
        ]
        """
        path_list: List[List[str]] = list(
            nx.all_shortest_paths(self._dg, srchw, dsthw))
        hops_list: List[List[Dict[str, str]]] = []

        valid_path_list: List[List[str]] = []
        for path in path_list:

            # FIXED: hops must be switches
            if len(path) == 2:
                continue
            invalidpath = False
            for hw in path[1:-1]:
                if "ARS" not in hw and "ACS" not in hw:
                    invalidpath = True
            #!for
            if invalidpath:
                continue

            valid_path_list.append(path)
            pairs = zip(path[0:-1], path[1:])
            hops: List[Dict[str, str]] = []
            for src, dst in pairs:
                hops.append(self._dg[src][dst])
            #!for
            hops_list.append(hops)
        #!for

        # NOT SHORTEST PATH BUT PATH..
        if len(valid_path_list) == 0:
            for path in nx.all_simple_paths(self._dg, srchw, dsthw, cutoff=3):
                invalidpath = False
                for hw in path[1:-1]:
                    if "ARS" not in hw and "ACS" not in hw:
                        invalidpath = True
                # !for
                if invalidpath:
                    continue

                valid_path_list.append(path)
                pairs = zip(path[0:-1], path[1:])
                hops: List[Dict[str, str]] = []
                for src, dst in pairs:
                    hops.append(self._dg[src][dst])
                # !for
                hops_list.append(hops)
            #!for

        return list(zip(valid_path_list, hops_list))
