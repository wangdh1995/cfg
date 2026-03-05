import common

if __name__ == "__main__":
    icdreader: common.IcdReader = common.IcdReader(
        "Files/Model System Elements")
    physgraph = icdreader.getphysgraph()
    common.view_phygraph(physgraph, "c919 physical graph")

    physgraph
