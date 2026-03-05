
import os
import glob
import re
from collections import OrderedDict
from lxml import etree
import itertools
import math
from util import *
from errors import Error
import rules as RULE


def getelement_(xmltree, xpath, cond_func):
    """
    get element by xpath and attribute match
    """ 
    
    paths = xpath.lstrip('/').split('/')
    print("[*getelement_]:"
        , 'xpath: '
        , xpath )
    if len(paths) == 0:
        raise Exception("xpath argument error")
    elems = xmltree.xpath(paths[0])
    elems = list(filter(cond_func, elems))
    for _ in range(len(paths) - 1):
        elems = [y for x in elems for y in x]
        elems = list(filter(cond_func, elems))
    print("size: ({})".format(len(elems))
         , '-' * 50 )
    return elems

def write_xml_to_file(root, path):
    with open(path, mode='w') as file:
        parser = etree.XMLParser(remove_blank_text=True)
        string = str(etree.tostring(root, pretty_print=True, encoding='unicode'))
        root = etree.XML(string, parser)
        output = str(etree.tostring(root, pretty_print=True, encoding='utf-8', xml_declaration=True).decode('utf-8'))
        file.write(output)
        print("[Info * Write to file]: ", file.name)


class FileManager:
    """
    File Mannager for xml files and etrees and cache management
    """
    def __init__(self, _workdir):
        self.__fileetrees = {}
        join = os.path.join
        self.DIRS = [join(_workdir, d) for d in os.listdir(_workdir) if os.path.isdir(join(_workdir, d))]
        self.__all_files = glob.glob(_workdir+'/**/*.xml', recursive=True)
        
    def getxmltree(self, _path):
        if _path in self.__fileetrees:
            return self.__fileetrees[_path]
        else:
            tree = self.__fileetrees[_path] = self.__xml2tree(_path)
            return tree

    def __xml2tree(self, _path):
        """
        xml2tree
        """
        with open(_path, "r", encoding="utf-8") as file:
            tree = etree.parse(file)
        root = tree.getroot()
        if not etree.iselement(root):
            raise Exception("error")
        return tree
    
    def get_all_files(self):
        return self.__all_files


class GuidCache:
    def __init__(self, _file_manager):
    
        self.__GUID_PORT = {} # {"guid":"<element>"}

        # Contruct GUID_PORT dictionary
        for path in _file_manager.get_all_files():
            self.__guid_build(_file_manager.getxmltree(path).getroot())
        

    def getelem(self, _guid):
        return self.__GUID_PORT.get(_guid, None)

    def __guid_build(self, _element):
        guid = _element.get('Guid')
        if guid is not None:
            self.__GUID_PORT[_element.get('Guid')] = _element
        for x in _element:
            self.__guid_build(x)
        return



class Aunt:
    """
    Organize class instance hardware logicbus relationships
    """
    def __init__(self, _file_manager):
        self.__file_manager = _file_manager
        self._name_file_dict = {}

        support = set(["Hosted Function", "Hosted Application", "Hardware"])
        def in_supported_folder(path):
            retval = False
            for x in support:
                if x in path:
                    retval = True
            return retval

        for path in iter(x for x in self.__file_manager.get_all_files() if True == in_supported_folder(x)):
            name = RULE.rule1_app_name(self.__file_manager.getxmltree(path))
            if name is None:
                continue
            else:
                self._name_file_dict[name] = path
        
        self._guid_cache = GuidCache(self.__file_manager)

    def getroot(self, name):
        file_man = self.__file_manager
        if name in self._name_file_dict:
            return file_man.getxmltree(self._name_file_dict[name]).getroot()
        else:
            raise Exception("[Critical] No file has name {} / Highly possible be a BUG".format(name))

 
    def getelem(self, guid):
        """
        delegate func
        """
        return self._guid_cache.getelem(guid)

    def getclassdef(self, _param):
        if not isinstance(_param, etree._Element):
            raise Exception("Argument Type Error")
        else:
            guid = _param.get('GuidDef')
            if guid is None:
                RULE.printtrace(Error.noguiddef, _param)
                return None
            elem = self._guid_cache.getelem(guid)
            if elem is None:
                RULE.printtrace(Error.noguiddefcorres, _param)
            return elem

    def getlogicbusfile(self):
        return filter(lambda x: "LogicalBuses.xml" in x, self.__file_manager.get_all_files())



    def getfile(self, _param):
        file_man = self.__file_manager
        if isinstance(_param, etree._Element):
            basename = os.path.basename(_param.base)
            basename = basename[:basename.rfind('.')]
            return self._name_file_dict.get(basename, None)
        if self.__is_basename(_param):
            return self._name_file_dict.get(basename, None)
        else:
            raise Exception("Argument Type Error")

    def __is_basename(self, _str):
        if _str.find('.xml') != -1:
            return False
        else:
            return True

