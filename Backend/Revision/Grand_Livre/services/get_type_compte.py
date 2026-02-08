def get_type_compte(compte_num):
    compte_str = str(compte_num)
    if compte_str.startswith("1") or compte_str.startswith("5"):
        return "passif"
    elif compte_str.startswith("2") or compte_str.startswith("6"):
        return "charge"
    elif compte_str.startswith("3") or compte_str.startswith("7"):
        return "produit"
    elif compte_str.startswith("4"):
        return "actif"
    else:
        return "autre"