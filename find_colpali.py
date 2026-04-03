import pkgutil, colpali_engine

for _, name, _ in pkgutil.walk_packages(
    colpali_engine.__path__, colpali_engine.__name__ + "."
):
    if name.endswith("ColPali"):
        print(name)