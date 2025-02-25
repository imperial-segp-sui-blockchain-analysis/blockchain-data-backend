from typing import Dict, Type, TypeVar


T = TypeVar("T")


# Recursively find all subclasses of ComposeAnalysis
def get_all_subclasses(
    type: Type[T],
) -> Dict[str, Type[T]]:

    subclasses = {}
    for subclass in type.__subclasses__():
        subclasses[subclass.__name__] = subclass
        subclasses.update(get_all_subclasses(subclass))

    return subclasses
