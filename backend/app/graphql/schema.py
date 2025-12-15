"""
GraphQL schema definition using Strawberry.
"""
import strawberry
from .queries import Query
from .mutations import Mutation


# Create GraphQL schema
schema = strawberry.Schema(query=Query, mutation=Mutation)

