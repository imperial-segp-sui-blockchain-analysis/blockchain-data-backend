from abc import ABC
import json
from typing import Any, Dict, Type
from typing_extensions import Self

import jsonpickle

from src.database.signature_provider import generate_hmac, verify_hmac


# This class informs of all the objects that can be stored into the Database
class DBEntity(ABC):
    def to_dict(self) -> Dict[str, Any]:
        # Serialize the object to a string using jsonpickle
        serialized_obj: str = str(jsonpickle.encode(self, indent=4))

        # Generate the HMAC of the serialized string
        hmac_signature = generate_hmac(serialized_obj)

        # Return the object and its HMAC signature as a dictionary
        result_dict = {
            "serialized_obj": json.loads(serialized_obj),
            "hmac_signature": hmac_signature,
        }

        return result_dict

    @classmethod
    def to_entity(cls: Type[Self], data_dict: Dict[str, Any]) -> Self:
        # Retrieve the serialized object and HMAC signature from the dictionary
        serialized_obj = data_dict.get("serialized_obj")
        stored_hmac = data_dict.get("hmac_signature")

        if not serialized_obj or not stored_hmac:
            raise ValueError("Missing serialized object or HMAC signature.")

        obj_string: str = json.dumps(serialized_obj, indent=4)

        # Verify if the HMAC matches the original message
        if not verify_hmac(obj_string, stored_hmac):
            raise ValueError("Data has been tampered with, HMAC verification failed.")

        # Deserialize the object back to its original form
        original_obj = jsonpickle.decode(obj_string)

        if not isinstance(original_obj, cls):
            raise ValueError(
                f"Object of incorrect type deserialised, ensure that '{cls}' is stored"
            )

        # Return the deserialized object (which is assumed to be of type DBEntity)
        return original_obj
