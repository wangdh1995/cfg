from xo.template.generate import get_meta_class, generate_pycode
import os
import sys
from collections import defaultdict
from x3 import x3, xml2tree

if __name__ == "__main__":
    dir = sys.argv[1]
    xml_roottag_fpath_table = defaultdict(list)
    model_python_str = ""
    for fileroot, _, files in os.walk(dir):
        for file in files:
            if file.startswith("."):
                continue
            fpath = os.path.join(fileroot, file)
            xml_roottag_fpath_table[xml2tree(fpath).getroot().tag].append(fpath)

    for tag, fpath_list in xml_roottag_fpath_table.items():
        meta_str = generate_pycode( get_meta_class(fpath_list) )
        model_python_str += meta_str
        print(tag)

    with open(os.path.join(dir, "xml-ormz-model.py"), "w") as file:
        file.write(model_python_str)
