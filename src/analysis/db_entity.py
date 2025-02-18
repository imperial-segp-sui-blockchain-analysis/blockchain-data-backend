from typing import Any, Dict, Type


# This class informs of all the objects that can be stored into the Database
class DBEntity:
    _subclasses: Dict[str, Type["DBEntity"]] = {}

    # this method gets all the subclasses of dbentity type
    @classmethod
    def _get_all_subclasses(cls) -> Dict[str, Type["DBEntity"]]:
        """Recursively gather all subclasses of DBEntity."""
        subclasses = {}
        for subclass in cls.__subclasses__():
            subclasses[subclass.__name__] = subclass
            subclasses.update(subclass._get_all_subclasses())
        return subclasses

    # these two methods are to compute this map only once
    @classmethod
    def _init_subclasses(cls) -> None:
        """Initialize the _subclasses mapping only once."""
        if not cls._subclasses:
            cls._subclasses = cls._get_all_subclasses()
            cls._subclasses["DBEntity"] = cls

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Ensure subclasses are registered upon definition."""
        super().__init_subclass__(**kwargs)
        DBEntity._init_subclasses()

    # This function converts the object into a dictionary to be stored in the DB
    def to_dict(self, add_type: bool = True) -> Dict[str, Any]:

        # helper function that recurses on the item only if it can be converted to a dict
        def to_dict_element(item: Any) -> Dict[str, Any] | str:
            return (
                DBEntity.to_dict(item, isinstance(item, DBEntity))
                if (hasattr(item, "__dict__") or hasattr(item, "to_dict"))
                else str(item)
            )

        result_dict: dict[str, Any] = {}

        # iterate through all the fields of the object
        for key, value in vars(self).items():
            if isinstance(value, list):
                result_dict[key] = [to_dict_element(item) for item in value]
            elif hasattr(value, "__dict__") or isinstance(value, DBEntity):
                result_dict[key] = {
                    k: to_dict_element(v) for k, v in vars(value).items()
                }
            else:
                result_dict[key] = value  # Store primitive types directly

        # Store the most specific subclass type for rebuilding
        if add_type:
            result_dict["_type"] = self.__class__.__name__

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
        cls: Type[DBEntity] = DBEntity._subclasses.get(class_type, DBEntity)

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
