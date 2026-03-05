# import related libs
import argparse
import glob
import os
import re
# Tags Catagories
from functools import reduce
from pprint import pprint

from lxml import etree


def getxpath(tree):
    # skip child indices
    p = re.compile(r'\[\d+\]')
    xpaths = [p.sub('', tree.getpath(elem)) for elem in tree.getroot().iter()]
    unique_xpaths = dict()
    for x in xpaths:
        if x in unique_xpaths:
            unique_xpaths[x] += 1
        else:
            unique_xpaths[x] = 1
    return unique_xpaths


def getattribs(tree, xpath):
    elems = tree.xpath(xpath)
    unique_keys_set = set([frozenset(dict(x.attrib).keys()) for x in elems])
    return list(unique_keys_set)


def gettree(xml_file):
    with open(xml_file, "r", encoding="utf-8") as file:
        tree = etree.parse(file)

    root = tree.getroot()
    if not etree.iselement(root):
        raise Exception("error")
    return tree


def analysis_xml(xml_file):
    tree = gettree(xml_file)
    xpaths = getxpath(tree)
    print("[*Breadcrumb Trail XML as below]:")
    for tag, count in xpaths.items():
        print("({:<4}) {}".format(count, tag))

    xpath_attribset = dict([(xpath, getattribs(tree, xpath))
                            for xpath in xpaths])
    print("[*XML Element Attributes]:")
    for xpath, attribs in xpath_attribset.items():
        print("xpath: {}".format(xpath))
        for cat in attribs:
            print("  @{}".format(list(cat)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='XML-document for human.')
    parser.add_argument("-i", "--input", required=True,
                        help="Path XML File")

    args = parser.parse_args()
    input_file = args.input
    analysis_xml(input_file)
