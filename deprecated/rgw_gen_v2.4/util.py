def atoi(text):
    return int(text) if text.isdigit() else text

def must(_maybe):
    if _maybe is None:
        raise Exception('None Error')
    else:
        return _maybe

def first(_list):
    """
    Haskell Funcion Usage
    """
    return _list[0]

def second(_list):
    return _list[1]

def third(_list):
    return _list[2]

def all__(_list):
    for x in _list:
        if x != first(_list):
            return False 
    return True

def fold_tuplelist(tuple_list):
    """
    Fold tuple list to dictionary

    Parameter
    ---------
    tuple_list : 
    """
    retval = dict()
    for x, y in tuple_list:
        if x not in retval:
            retval[x] = [y]
        else:
            retval[x].append(y)
    return retval


