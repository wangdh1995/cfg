import json

from lxml import etree
from lxml.etree import XInclude
from x3 import xml2tree

import common

# setup networkx graph
icdreader = common.IcdReader("Files/Model System Elements")

nettopo = common.NetworkTopo(icdreader.getphysgraph())

nodes = nettopo.nodes()

json_object = {}

catagory = {
    "hardware/lru": 1,
    "hardware/switch": 2,
    "hardware/gpm": 3,
    "hardware/riu": 4
}

if __name__ == "__main__":

    json_object = {"nodes": [
        {"id": node, "group": catagory[nodes[node]["Type"]]} for node in nodes]}
    json_object["links"] = [{"source": node, "target": target}
                            for node in nodes for target in nettopo.out_hws(node)]

    with open('data.json', 'w') as outfile:
        json.dump(json_object, outfile)
