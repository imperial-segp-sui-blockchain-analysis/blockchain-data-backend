from src.pipeline.ingestor_pipeline.ingest_graphql_builder import (
    GraphQLAddressField,
    GraphQLField,
    GraphQLQueryBuilder,
)


def test_subscription_query() -> None:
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

    # Define a variable for the query.
    builder.add_variable("startTimestampMs", "Int!", None)
    builder.add_variable("endTimestampMs", "Int!", None)

    # Add the user field to the query.
    builder.add_field(user_field)

    # Generate the query string and get the variables.
    query_str = builder.build()
    expected_str = ""

    with open("tests/graphql_outputs/subscription_query.txt", "r") as f:
        expected_str = f.read()

    assert query_str == expected_str


def test_standard_query_with_sublevels() -> None:
    # Create the builder with the operation name.
    builder = GraphQLQueryBuilder(operation_type="query", operation_name="testQuery")

    inner_field = GraphQLField(
        name="innerField",
        subfields=[GraphQLField("innerId"), GraphQLField("innerName")],
        arguments={"innerArg": "$innerArg"},
    )

    simple_field = GraphQLField(
        name="simpleField",
        subfields=[GraphQLField("simpleId"), GraphQLField("simpleName")],
    )

    # Build the user field with arguments and subfields.
    user_field = GraphQLField(
        name="normalField",
        arguments={"id": "$userId"},  # Use $userId to indicate the variable.
        subfields=[GraphQLField("id"), simple_field, inner_field],
    )

    query_str = builder.add_field(user_field).build()
    expected_str = ""

    with open("tests/graphql_outputs/standard_query_sublevels.txt", "r") as f:
        expected_str = f.read()

    assert query_str == expected_str


def test_multiple_main_fields() -> None:
    builder = GraphQLQueryBuilder(
        operation_type="query", operation_name="testMulFields"
    )

    builder.add_field(GraphQLAddressField("base"))
    builder.add_field(GraphQLField(name="timestamp"))

    query_str = builder.build()
    expected_str = ""

    with open("tests/graphql_outputs/multiple_main_fields.txt", "r") as f:
        expected_str = f.read()

    assert query_str == expected_str


def test_graphql_address_field() -> None:
    query_str = (
        GraphQLQueryBuilder(operation_type="query", operation_name="addressField")
        .add_field(GraphQLAddressField("userAddr"))
        .build()
    )
    expected_str = ""

    with open("tests/graphql_outputs/address_field.txt", "r") as f:
        expected_str = f.read()

    assert query_str == expected_str
