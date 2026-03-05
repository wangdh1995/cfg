import argparse
import os
from copy import copy, deepcopy
from multiprocessing import Process
from typing import Any, Dict, List

from tqdm import tqdm
from x3 import x3, xml2tree

from common.operation import fold_tuplelist


def transform(fpath: str, ofpath: str):

    arow = {
        "VL": "",
        "SubVL": "",
        "ComPortTx": "",
        "ComPortRx": "",
        "VLPath": "",
        "lineno": -1,
        "file": ""
    }

    root = xml2tree(fpath).getroot()

    vls = x3(root).selectall("VirtualLink")
    sheet = []

    for i in tqdm(range(len(vls)), desc="Parsing VLs...", ncols=100):
        vl = vls[i]
        txref_guid_dict: Dict[str, x3] = dict(vl.selectall(
            ".//ComPortTx/Port_Ref").map(lambda x: (x.attrib("Guid"), x)))
        vlpath_dest_dict: Dict[str, List[x3]] = fold_tuplelist(
            vl.selectall("VLPath").map(lambda x: (x.attrib("Destination"), x)))
        for comportrx in vl.selectall(".//ComPortRx"):
            row = copy(arow)
            row["ComPortRx"] = comportrx.attrib("Name")
            txport_ref: x3 = comportrx.select("TxPort_Ref")
            if txport_ref.attrib("Guid") in txref_guid_dict:
                comporttx: x3 = txref_guid_dict[txport_ref.attrib(
                    "Guid")].parent()
                row["ComPortTx"] = comporttx.attrib("Name")
                row["SubVL"] = comporttx.attrib("SubVLID")
            else:
                pass
            row["VL"] = vl.attrib("Name")
            for rxport_ref in comportrx.selectall("Port_Ref"):
                if rxport_ref.attrib("Name") in vlpath_dest_dict:
                    row["VLPath"] = ';'.join(map(lambda x: x.attrib(
                        "Name"), vlpath_dest_dict[rxport_ref.attrib("Name")]))
                else:
                    pass
            #!for
            row["file"], row["lineno"] = comportrx.getsourcefile()
            sheet.append(row)
        #!for
    #!for

    import csv
    with open(ofpath, 'w') as f:
        w = csv.DictWriter(f, arow.keys())
        w.writeheader()
        for row in sheet:
            w.writerow(row)
        print("write to file: %s" % ofpath)


if __name__ == "__main__":
    description = """
    VL validator module - build on 2019-02-26 10:49:31 - last version 93184a6d62

    example usage: `python main_vlvalidator.py <function> parameters`

    # --------------------------------------
    # Transform VL.xml to V1_typed.csv 
    # --------------------------------------
    usage: `python main_vlvalidator.py transform -f/--file=vl.xml [-o/--out=v1.csv]`

    """

    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('function', type=str,
                        help="function", choices=["transform"])
    parser.add_argument("-f", "--file", type=str, help="input file")
    parser.add_argument("-o", "--out", type=str,
                        help="output file", default="v1.csv")

    args = parser.parse_args()

    if args.function == "transform":
        if args.file is None or os.path.isfile(args.file) == False:
            print(
                "input file error - usage: `python main_vlvalidator.py transform -f=vl.xml [-o=v1.csv]`")
            print("use -h for help")
        #!if
        transform(args.file, args.out)
