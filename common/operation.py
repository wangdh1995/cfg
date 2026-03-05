from typing import Any, Dict, FrozenSet, Hashable, List, Optional, Tuple

from x3 import x3


def fold_tuplelist(tuple_list: List[Tuple[Hashable, Any]]) -> Dict[Hashable, List[Any]]:
    """
    Fold tuple list to dictionary

    Parameter
    ---------
    tuple_list : 
    """
    retval: Dict[Hashable, List[Any]] = dict()
    for x, y in tuple_list:
        if x not in retval:
            retval[x] = [y]
        else:
            retval[x].append(y)
    return retval


def recursive_parent(subelem: x3, *, tags: FrozenSet[str]) -> Optional[x3]:
    """Recursively get parent element to root if not found specific tag
    """
    def recursive_parent_internal(elem: x3) -> Optional[x3]:
        if elem._elem is None:
            return None
        if elem.tag in tags:
            return elem
        if elem.parent() is not None:
            return recursive_parent_internal(elem.parent())
        else:
            return None

    return recursive_parent_internal(subelem)


def get_only_child(elem: x3):
    # channel to channel message
    if len(elem) != 1:
        return None
    return elem[0]
