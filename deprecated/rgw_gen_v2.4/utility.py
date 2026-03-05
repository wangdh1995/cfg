from datetime import datetime
from collections import deque
from lxml import etree
from typing import Dict, Any, Optional, Hashable, Deque

class LRUCacheItem:
    """Data structure of items stored in cache"""
    def __init__(self, key: Hashable, value: Any = None):
        self.__key = key
        self.value = value or key
        self.timestamp = datetime.now()

    def __eq__(self, other) -> bool:
        return self.key is other.key

    @property
    def key(self):
        return self.__key


class LRUCache:
    """A sample class that implements LRU algorithm"""
    def __init__(self, length: int):
        self.__length: int = length
        self.__hash: Dict[Hashable, Any] = {}
        self.__item_list: Deque[LRUCacheItem] = deque()

    def insert(self, item: LRUCacheItem):
        if item.key in self.__hash:
            self.rankup(item)
        else:
            if len(self.__item_list) == self.__length:
                lru_item = self.__item_list.pop()
                del self.__hash[lru_item.key]
            #!if
            self.__hash[item.key] = item
            self.__item_list.appendleft(item)

    def rankup(self, item: LRUCacheItem):
        item_index = self.__item_list.index(item)
        del self.__item_list[item_index]
        self.__item_list.appendleft(item)

    def get(self, key: Hashable) -> Optional[LRUCacheItem]:
        if key not in self.__hash:
            return None
        item = self.__hash[key]
        self.rankup(item)
        return item
        



class XmlFilePuller:
    """Xml File Mannager for xml files and etrees and cache management
    """
    def __init__(self, cachesize: int = 200):
        # CacheDict[fpath, etree]
        self.__lrucache: LRUCache = LRUCache(cachesize)
        
    def get(self, fpath: str) -> etree.ElementTree:
        item = self.__lrucache.get(fpath)
        if item:
            return item.value

        item = LRUCacheItem(fpath, self.__xml2tree(fpath))
        self.__lrucache.insert(item)
        return item.value

    def __xml2tree(self, fpath: str) -> etree.ElementTree:
        """
        xml2tree
        """
        with open(fpath, "r", encoding="utf-8") as file:
            tree = etree.parse(file)
        root = tree.getroot()
        if not etree.iselement(root):
            raise Exception("error")
        return tree

class XmlElemPuller:
    """Xml Element Puller for elements with Guid quick finding
    """
    def __init__(self, xmlpuller: XmlFilePuller, cachesize=200):
        self.__xmlpuller = xmlpuller

        # CacheDict[fpath, Dict[guid, etree._Element]]
        self.__lrucache: LRUCache = LRUCache(cachesize)
    
    def get(self, fpath: str, guid: str) -> Optional[etree._Element]:
        item = self.__lrucache.get(fpath)
        if item:
            return item.value.get(guid, None) # type: ignore
        
        guid_elem_map = {}
        for elem in self.__xmlpuller.get(fpath).getroot().iter():
            elem_guid = elem.attrib.get("Guid", None)
            if not elem_guid:
                continue
            guid_elem_map[elem_guid] = elem
        
        item = LRUCacheItem(fpath, guid_elem_map)
        self.__lrucache.insert(item)
        return item.value.get(guid, None) # type: ignore
