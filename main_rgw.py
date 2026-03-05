#
#                             ==(W{==========-      /===-
#                               ||  (.--.)         /===-_---~~~~~~~~~------____
#                               | \_,|**|,__      |===-~___                _,-'
#                  -==\\        `\ ' `--'   ),    `//~\\   ~~~~`---.___.-~~
#              ______-==|        /`\_. .__/\ \    | |  \\           _-~`
#        __--~~~  ,-/-==\\      (   | .  |~~~~|   | |   `\        ,'
#     _-~       /'    |  \\     )__/==0==-\<>/   / /      \      /
#   .'        /       |   \\      /~\___/~~\/  /' /        \   /'
#  /  ____  /         |    \`\.__/-~~   \  |_/'  /          \/'
# /-'~    ~~~~~---__  |     ~-/~         ( )   /'        _--~`
#                   \_|      /        _) | ;  ),   __--~~
#                     '~~--_/      _-~/- |/ \   '-~ \
#                    {\__--_/}    / \\_>-|)<__\      \
#                    /'   (_/  _-~  | |__>--<__|      |
#                   |   _/) )-~     | |__>--<__|      |
#                   / /~ ,_/       / /__>---<__/      |
#                  o-o _//        /-~_>---<__-~      /
#                  (^(~          /~_>---<__-      _-~
#                 ,/|           /__>--<__/     _-~
#              ,//('(          |__>--<__|     /                  .----_
#             ( ( '))          |__>--<__|    |                 /' _---_~\
#          `-)) )) (           |__>--<__|    |               /'  /     ~\`\
#         ,/,'//( (             \__>--<__\    \            /'  //        ||
#       ,( ( ((, ))              ~-__>--<_~-_  ~--____---~' _/'/        /'
#     `~/  )` ) ,/|                 ~-_~>--<_/-__       __-~ _/
#   ._-~//( )/ )) `                    ~~-'_/_/ /~~~~~~~__--~
#    ;'( ')/ ,)(                              ~~~~~~~~~~
#   ' ') '( (/
#     '   '  `
import argparse
import os
import re
import sys
import uuid
from sys import exit

from quixote.core import QTunnel

import RGW_
from RGW_.icdexpert import IcdExpert
from RGW_.icdfiles import IcdReader,NetworkTopo
from RGW_.rgwrs422inbuild import RgwRS422InBuild
from RGW_.rgwa429inbuild import RgwA429InBuild
from RGW_.rgwa664inbuild import RgwA664InBuild
from RGW_.rgwa825inbuild import RgwA825InBuild
from RGW_.rgwanaloginbuild import RgwAnalogInBuild
from RGW_.rgwrpdpsorter import RgwRPDPSorter
from RGW_.rpdptracer import RPDPTracer

RGW_VERSION: str = RGW_.VERSION


# if sys.platform == "win32":
#     import os
#     os.environ["PATH"] += os.pathsep + os.path.abspath(r'c:/ProgramData/Anaconda3/Library/bin/graphviz/')
#     # from graphviz import Digraph


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="rgw generate - build on 2019-04-17 10:40 - last version  c1a8a14a8f")

    parser.add_argument("-i", "--ICD_DIR", required=True,
                        help="folder location of ICD")
    parser.add_argument("-o", "--OUT_DIR", required=True,
                        help="output folder location")
    args = parser.parse_args()

    if not os.path.isdir(args.ICD_DIR):
        print("ICD folder is not valid! \nuse -h for help")
        exit(-1)

    if not os.path.isdir(args.OUT_DIR):
        try:
            os.makedirs(args.OUT_DIR)
        except FileNotFoundError:
            print("output Dir is not valid! \nuse -h for help")
            exit(-1)


    Icdreader: IcdReader = IcdReader(args.ICD_DIR)
    Nettopo = NetworkTopo(Icdreader.getphysgraph())

    icdexpert = IcdExpert(args.ICD_DIR)
    rpdptracer = RPDPTracer()
    rgwrpdpsorter = RgwRPDPSorter(Nettopo)

    tunnel1 = QTunnel(lambda rdiu_ipaddresslist: [
                      rdiu for rdiu, ip in rdiu_ipaddresslist])

    rpdptracer.rbind("app_type_class_fpathlist", icdexpert)
    rgwrpdpsorter.rbind("rdiulist", tunnel1).rbind(
        "rdiu_ipaddresslist", icdexpert)
    rgwrpdpsorter.rbind("hwlbportlist", icdexpert)
    rgwrpdpsorter.rbind("linked_dport_rport_table", rpdptracer)
    rgwrpdpsorter.rbind("dpe_rp_table", rpdptracer) 
    rgwrpdpsorter.rbind("emb_rp_dp_table", rpdptracer)

    rgwrs422inbuild = RgwRS422InBuild(version=RGW_VERSION, outdir=args.OUT_DIR,icdreader=Icdreader)
    rgwrs422inbuild.rbind("rdiu_ipaddresslist", icdexpert)
    rgwrs422inbuild.rbind("app_type_class_fpathlist", icdexpert)
    rgwrs422inbuild.rbind("rgw_linked_dport_rport_table", rgwrpdpsorter)
    rgwrs422inbuild.rbind("rgw_dpe_rp_table", rgwrpdpsorter)

    rgwa429inbuild = RgwA429InBuild(version=RGW_VERSION, outdir=args.OUT_DIR,icdreader=Icdreader)
    rgwa429inbuild.rbind("rdiu_ipaddresslist", icdexpert)
    rgwa429inbuild.rbind("app_type_class_fpathlist", icdexpert)
    rgwa429inbuild.rbind("rgw_linked_dport_rport_table", rgwrpdpsorter)
    rgwa429inbuild.rbind("rgw_dpe_rp_table", rgwrpdpsorter)

    rgwanaloginbuild = RgwAnalogInBuild(
        version=RGW_VERSION, outdir=args.OUT_DIR,icdreader=Icdreader)
    rgwanaloginbuild.rbind("rdiu_ipaddresslist", icdexpert)
    rgwanaloginbuild.rbind("app_type_class_fpathlist", icdexpert)
    rgwanaloginbuild.rbind("rgw_linked_dport_rport_table", rgwrpdpsorter)
    rgwanaloginbuild.rbind("rgw_dpe_rp_table", rgwrpdpsorter)
    rgwanaloginbuild.rbind("emb_rp_dp_table", rpdptracer)

    rgwa825inbuild = RgwA825InBuild(version=RGW_VERSION, outdir=args.OUT_DIR,icdreader=Icdreader)
    rgwa825inbuild.rbind("rdiu_ipaddresslist", icdexpert)
    rgwa825inbuild.rbind("app_type_class_fpathlist", icdexpert)
    rgwa825inbuild.rbind("rgw_linked_dport_rport_table", rgwrpdpsorter)
    rgwa825inbuild.rbind("rgw_dpe_rp_table", rgwrpdpsorter)

    rgwa664inbuild = RgwA664InBuild(version=RGW_VERSION, outdir=args.OUT_DIR,icdreader=Icdreader)
    rgwa664inbuild.rbind("rdiu_ipaddresslist", icdexpert)
    rgwa664inbuild.rbind("app_type_class_fpathlist", icdexpert)
    rgwa664inbuild.rbind("rgw_linked_dport_rport_table", rgwrpdpsorter)
    rgwa664inbuild.rbind("rgw_dpe_rp_table", rgwrpdpsorter)

    rpdptracer.setProtocol(rpdptracer.RS422DP_TO_A664RP)
    rgwrs422inbuild.eval(timeit=True)
    rpdptracer.setProtocol(rpdptracer.A664DP_TO_LOWSPEEDRP)
    rgwa664inbuild.eval(timeit=True)
    rpdptracer.setProtocol(rpdptracer.A429DP_TO_A664RP)
    rgwa429inbuild.eval(timeit=True)
    rpdptracer.setProtocol(rpdptracer.ANALOGDP_TO_A664RP)
    rgwanaloginbuild.eval(timeit=True)
    rpdptracer.setProtocol(rpdptracer.A825DP_TO_A664RP)
    rgwa825inbuild.eval(timeit=True)
