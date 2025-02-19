from abc import ABC, abstractmethod
from typing import Any, Dict, Type


# This class informs of all the objects that can be stored into the Database
class DBEntity(ABC):
    _subclasses: Dict[str, Type["DBEntity"]] = {}

    @staticmethod
    def _get_all_subclasses(
        type: Type["DBEntity"],
    ) -> Dict[str, Type["DBEntity"]]:
        if DBEntity._subclasses:
            return DBEntity._subclasses

        subclasses = {}
        for subclass in type.__subclasses__():
            subclasses[subclass.__name__] = subclass
            subclasses.update(DBEntity._get_all_subclasses(subclass))  # Recursive call

        return subclasses

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        pass

    @staticmethod
    # This function converts the object into a dictionary to be stored in the DB
    def type_to_dict(type: "DBEntity", add_type: bool = True) -> Dict[str, Any]:

        # helper function that recurses on the item only if it can be converted to a dict
        def to_dict_element(item: Any) -> Dict[str, Any] | str:
            if hasattr(item, "__dict__") or hasattr(item, "to_dict"):
                return DBEntity.type_to_dict(item, isinstance(item, DBEntity))

            elif hasattr(item, "__str__"):
                return str(item)

            else:
                raise TypeError(
                    "Item cannot be written to the DB, implement a __str__ or make it a DBEntity"
                )

        result_dict: dict[str, Any] = {}

        # iterate through all the fields of the object
        for key, value in vars(type).items():
            if isinstance(value, list):
                result_dict[key] = [to_dict_element(item) for item in value]
            elif hasattr(value, "__dict__") or isinstance(value, DBEntity):
                result_dict[key] = {
                    k: to_dict_element(v) for k, v in vars(value).items()
                }
            elif hasattr(value, "__str__"):
                result_dict[key] = value  # Store primitive types directly
            else:
                raise TypeError(
                    f"The class {value.__class__} of attribute {key} cannot be written to DB. Supported types are list, dict and types implementing __str__"
                )
        # Store the most specific subclass type for rebuilding
        if add_type:
            result_dict["_type"] = type.__class__.__name__

        return result_dict

    # this function takes a dictionary from the database and converts it back into the entity
    @staticmethod
    def to_entity(data_dict: Dict[str, Any]) -> "DBEntity":
        if "_type" in data_dict:
            class_type = data_dict.pop("_type")
        else:
            raise ValueError(
                "Missing '_type' field in the entity, database entity is malformed."
            )

        # Resolve to the correct constructor
        cls: Type[DBEntity] = DBEntity._get_all_subclasses(DBEntity).get(class_type, DBEntity)  # type: ignore

        for key, value in data_dict.items():
            if isinstance(value, list):
                data_dict[key] = [
                    DBEntity.to_entity(item) if isinstance(item, Dict) else item
                    for item in value
                ]
            elif isinstance(value, dict):
                data_dict[key] = DBEntity.to_entity(value)
            else:
                data_dict[key] = value

        return cls(**data_dict)
