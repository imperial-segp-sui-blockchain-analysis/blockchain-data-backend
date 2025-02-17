from typing import Dict, List, Optional, Tuple


class GraphQLField:
    def __init__(
        self,
        name: str,
        alias: Optional[str] = None,
        arguments: Optional[Dict[str, str]] = None,
        subfields: List["GraphQLField"] = [],
    ):
        """
        :param name: The field name.
        :param alias: Optional alias for the field.
        :param arguments: A dict of arguments for the field.
        :param subfields: A list of GraphQLField instances representing nested fields.
        """
        self.name = name
        self.alias = alias
        self.arguments = arguments or {}
        self.subfields = subfields

    def to_string(self, indent: int = 1) -> str:
        indent_str = "  " * indent
        alias_str = f"{self.alias}: " if self.alias else ""

        # Build arguments string (if any)
        args_str = ""
        if self.arguments:
            args_list = []
            for key, value in self.arguments.items():
                # If the argument is meant to be a variable, assume it's passed in with a $ prefix.
                if isinstance(value, str) and value.startswith("$"):
                    args_list.append(f"{key}: {value}")
                elif isinstance(value, str):
                    args_list.append(f'{key}: "{value}"')
                elif isinstance(value, bool):
                    args_list.append(f"{key}: {'true' if value else 'false'}")
                else:
                    args_list.append(f"{key}: {value}")
            args_str = "(" + ", ".join(args_list) + ")"

        # Begin with the field's own line.
        field_str = f"{indent_str}{alias_str}{self.name}{args_str}"

        # If there are subfields, add them with increased indentation.
        if self.subfields:
            subfields_str = "\n".join(
                field.to_string(indent + 1) for field in self.subfields
            )
            field_str += " {\n" + subfields_str + f"\n{indent_str}}}"
        return field_str

    def __str__(self) -> str:
        return self.to_string()


class GraphQLQueryBuilder:
    def __init__(
        self, operation_type: str = "query", operation_name: Optional[str] = None
    ):
        """
        :param operation_type: "query", "mutation", or "subscription"
        :param operation_name: Optional name of the operation.
        """
        self.operation_type = operation_type
        self.operation_name = operation_name
        self.fields: List[GraphQLField] = []  # top-level fields
        self.variables: Dict[str, str] = (
            {}
        )  # mapping from variable name to GraphQL type (e.g. "ID!")
        self.variable_values: Dict[str, Optional[str]] = (
            {}
        )  # mapping from variable name to actual value

    def add_field(self, field: GraphQLField) -> "GraphQLQueryBuilder":
        self.fields.append(field)
        return self  # Enable chaining

    def add_variable(
        self, name: str, var_type: str, value: Optional[str]
    ) -> "GraphQLQueryBuilder":
        """
        Add a variable definition to the query.

        :param name: Variable name (without the '$').
        :param var_type: GraphQL type string (e.g. "ID!" or "String")
        :param value: The actual value to send when executing the query.
        """
        self.variables[name] = var_type
        self.variable_values[name] = value
        return self

    def build(self) -> str:
        # Build variable definitions, if any.
        var_defs = ""
        if self.variables:
            var_defs = (
                "("
                + ", ".join(
                    f"${name}: {var_type}" for name, var_type in self.variables.items()
                )
                + ")"
            )

        op_name_str = f" {self.operation_name}" if self.operation_name else ""
        # Build the fields with an indent level of 1.
        fields_str = "\n".join(field.to_string(indent=1) for field in self.fields)
        query_str = f"{self.operation_type}{op_name_str}{var_defs} {{\n{fields_str}\n}}"
        return query_str

    def build_with_variables(self) -> Tuple[str, Dict[str, Optional[str]]]:
        """
        Returns a tuple of (query_string, variable_values_dict)
        """
        return self.build(), self.variable_values


class GraphQLAddressField(GraphQLField):
    def __init__(self, name: str, alias: Optional[str] = None):
        super().__init__(
            name, alias, arguments=None, subfields=[GraphQLField("address")]
        )


def build_ingestor_query() -> str:
    builder = GraphQLQueryBuilder(
        operation_type="subscription", operation_name="getData"
    )

    objects = GraphQLField(
        "objects",
        subfields=[
            GraphQLAddressField("unwrappedObjects"),
            GraphQLAddressField("mutatedObjects"),
            GraphQLAddressField("deletedObjects"),
            GraphQLAddressField("newObjects"),
            GraphQLAddressField("wrappedObjects"),
        ],
    )

    field = GraphQLField(
        "transactionStream",
        subfields=[
            GraphQLField(
                "transactions",
                subfields=[
                    GraphQLField("timestamp"),
                    objects,
                    GraphQLAddressField("sender"),
                ],
            )
        ],
        arguments={
            "startTimestampMs": "$startTimestampMs",
            "endTimestampMs": "$endTimestampMs",
        },
    )

    return (
        builder.add_variable("startTimestampMs", "Int!", None)
        .add_variable("endTimestampMs", "Int!", None)
        .add_field(field)
        .build()
    )


def test_query() -> None:
    # Create the builder with the operation name.
    builder = GraphQLQueryBuilder(
        operation_type="subscription", operation_name="getData"
    )

    # Build the user field with arguments and subfields.
    user_field = GraphQLField(
        name="user",
        arguments={"id": "$userId"},  # Use $userId to indicate the variable.
        subfields=[GraphQLField("id"), GraphQLField("name"), GraphQLField("email")],
    )

    print(user_field.to_string())

    # Define a variable for the query.
    builder.add_variable("startTimestampMs", "Int!", None)
    builder.add_variable("endTimestampMs", "Int!", None)

    # Add the user field to the query.
    builder.add_field(user_field)

    # Generate the query string and get the variables.
    query_str = builder.build()

    print("Generated GraphQL Query:")
    print(query_str)


if __name__ == "__main__":
    print(build_ingestor_query())
