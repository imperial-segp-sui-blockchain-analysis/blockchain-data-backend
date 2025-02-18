from typing import Any, Dict, Type

from src.analysis.analysis import JSONSerialisable


def get_all_subclasses(
    type: Type[JSONSerialisable],
) -> Dict[str, Type[JSONSerialisable]]:
    """Recursively fetch all subclasses of a given class."""
    subclasses = {}
    for subclass in type.__subclasses__():
        subclasses[subclass.__name__] = subclass
        subclasses.update(get_all_subclasses(subclass))  # Recursive call

    return subclasses


JSON_subclasses = get_all_subclasses(JSONSerialisable)


class JSONFormatter:

    @staticmethod
    def from_dict(data_dict: Dict[str, Any]) -> JSONSerialisable:
        if "_type" in data_dict:
            class_type = data_dict.pop("_type")
        else:
            raise ValueError("Missing '_type' field in data_dict")

        # Dynamically fetch subclasses to resolve correct class
        class_map = JSON_subclasses
        class_map["JSONSerialisable"] = JSONSerialisable  # Include base class

        # Resolve the correct subclass
        cls: Type[JSONSerialisable] = class_map.get(class_type, JSONSerialisable)

        for key, value in data_dict.items():  # Get all instance attributes
            if isinstance(value, list):
                data_dict[key] = [
                    JSONFormatter.from_dict(item) if isinstance(item, Dict) else item
                    for item in value
                ]
            elif isinstance(value, dict):
                data_dict[key] = JSONFormatter.from_dict(value)
            else:
                data_dict[key] = value

        return cls(**data_dict)
