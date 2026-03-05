import gc
from collections import deque
from datetime import datetime
from typing import Any, Deque, Dict, Hashable, Optional

from lxml import etree


# ==========================================
#   Memory Utilities
# ==========================================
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
                gc.collect()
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


# ==========================================
#   File Utilities
# ==========================================
class XmlFilePuller:
    """Xml File Mannager for xml files and etrees and cache management
    """

    def __init__(self, *, cachesize: int):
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

    def __init__(self, xmlpuller: XmlFilePuller, *, cachesize: int):
        self.__xmlpuller = xmlpuller

        # CacheDict[fpath, Dict[guid, etree._Element]]
        self.__lrucache: LRUCache = LRUCache(cachesize)

    def get(self, fpath: str, guid: str) -> Optional[etree._Element]:
        item = self.__lrucache.get(fpath)
        if item:
            return item.value.get(guid, None)  # type: ignore

        guid_elem_map = {}
        for elem in self.__xmlpuller.get(fpath).getroot().iter():
            elem_guid = elem.attrib.get("Guid", None)
            if not elem_guid:
                continue
            guid_elem_map[elem_guid] = elem

        item = LRUCacheItem(fpath, guid_elem_map)
        self.__lrucache.insert(item)
        return item.value.get(guid, None)  # type: ignore


# ==========================================
#   Logger
# ==========================================
class NonVervoseLogger:
    def __init__(self, qlogger, *, lmax=10, nchar=10):
        self.qlogger = qlogger
        self._nchar: int = nchar
        self._lmax: int = lmax
        #
        self._last: str = ""
        self._count: int = 1
        self._lastfunc = None

    def log(self, msg: str, func):
        if func != self._lastfunc:
            self._count = 1
            self._last = ""
            self._lastfunc = func

        if self._last != msg[:self._nchar]:
            self._count = 1
            self._last = msg[:self._nchar]
        else:
            self._count += 1

        if self._count <= self._lmax:
            func(msg)
        elif self._count == self._lmax + 1:
            func("(...)")
        else:
            pass

    def debug(self, msg: str):
        self.log(msg, self.qlogger.debug)

    def warn(self, msg: str):
        self.log(msg, self.qlogger.warn)

    def info(self, msg: str):
        self.log(msg, self.qlogger.info)

    def critical(self, msg: str):
        self.log(msg, self.qlogger.critical)

    def error(self, msg: str):
        self.log(msg, self.qlogger.error)
