import argparse
import os
from pprint import pprint
from sys import exit

from quixote.core import QNode, qlog, qtimer
from x3 import x3, xml2file

import common
from common.modules.rpdptracer import RPDPTracer

qlog = common.utility.NonVervoseLogger(qlog)


class Ncfg:
    def __init__(self):
        # ICD
        self.app_src = None  # DP
        self.app_dst = None  # RP
        # CFG
        self.trans_src = None  # ES/SendPort
        self.trans_dst = None  # ES/RecvPort
        self.netw_vl = None  # VL/VL
        self.netw_src_esvl = None  # ES/SndVL
        self.netw_dst_esvl = None  # ES/RcvVL
        self.dl_swnet = None  # SwichNetCfg/?


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Network Validator - build on 2019-02-26 10:49:31 - last version 93184a6d62")

    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD which contains both ICD and RGW")
    parser.add_argument("-o", "--OUT_PATH", required=True,
                        help="output file path")

    args = parser.parse_args()

    if not os.path.isdir(args.ICD_DIR):
        print("ICD folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(os.path.dirname(args.OUT_PATH)):
        print("output path is not valid! \nuse -h for help")
        exit(-1)

    icdreader = common.IcdReader(args.ICD_DIR)
    rpdptracer = RPDPTracer(icdreader)
    rpdptracer.protocal = RPDPTracer.A664DP_TO_A664RP
    rpdptracer.update()

    pprint(len(rpdptracer.qout.dport_rport_table))

    ncfg = Ncfg()

    # 1. CSV --> Index Table.csv 建立匹配关系，建表

    # 2. Configuration 属性验证，输出相同的配置文件结构和目录

    # 3. C++ QT 显示 （QT）
