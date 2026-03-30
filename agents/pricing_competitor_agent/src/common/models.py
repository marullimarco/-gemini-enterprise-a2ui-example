from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class FoodCategory(str, Enum):
    appetizers = "appetizers"
    brunch = "brunch"
    coffee = "coffee"
    desserts = "desserts"
    mains = "mains"
    panini = "panini"
    pasta = "pasta"
    pizza = "pizza"
    salads = "salads"
    sides = "sides"
    wines = "wines"


class Addon(BaseModel):
    name: str = Field(..., description="Name of the addon")
    price: float = Field(..., description="Price of the addon")


class Food(BaseModel):
    item_id: str = Field(..., description="Unique identifier for the food item")
    name: str = Field(..., description="Name of the food item")
    description: str = Field(..., description="Description of the food item")
    price: float = Field(..., description="Price of the food item")
    category: FoodCategory = Field(..., description="Category of the food item")
    availableAddons: List[Addon] = Field(
        default_factory=list, description="List of available addons for the food item"
    )
