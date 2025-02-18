from typing import Any, Dict, Type

from src.analysis.analysis import DBEntity


# this function recursively gets all the subclasses that are a database entity
def get_all_subclasses(
    type: Type[DBEntity],
) -> Dict[str, Type[DBEntity]]:
    subclasses = {}
    for subclass in type.__subclasses__():
        subclasses[subclass.__name__] = subclass
        subclasses.update(get_all_subclasses(subclass))

    return subclasses


DBEntity_subclasses = get_all_subclasses(DBEntity)


class DBFormatter:

    # this function takes a dictionary from the database and converts it back into the entity
    @staticmethod
    def from_dict(data_dict: Dict[str, Any]) -> DBEntity:
        if "_type" in data_dict:
            class_type = data_dict.pop("_type")
        else:
            raise ValueError(
                "Missing '_type' field in the entity, database entity is malformed."
            )

        class_map = DBEntity_subclasses
        class_map["DBEntity"] = DBEntity

        # Resolve to the correct constructor
        cls: Type[DBEntity] = class_map.get(class_type, DBEntity)

        for key, value in data_dict.items():
            if isinstance(value, list):
                data_dict[key] = [
                    DBFormatter.from_dict(item) if isinstance(item, Dict) else item
                    for item in value
                ]
            elif isinstance(value, dict):
                data_dict[key] = DBFormatter.from_dict(value)
            else:
                data_dict[key] = value

        return cls(**data_dict)
