from pydantic import BaseModel, Field, ConfigDict, model_validator


class ProductTemplate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    product_name: str = Field(min_length=1)
    brand: str = Field(min_length=1)
    subcategory: str = Field(min_length=1)

    min_price: float = Field(gt=0)
    max_price: float = Field(gt=0)

    min_margin_pct: float = Field(gt=0, lt=100)
    max_margin_pct: float = Field(gt=0, lt=100)

    popularity_score: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def validate_ranges(self):

        if self.min_price > self.max_price:
            raise ValueError("Invalid product price range")

        if self.min_margin_pct > self.max_margin_pct:
            raise ValueError("Invalid product margin range")

        return self


class CategoryKnowledge(BaseModel):

    model_config = ConfigDict(extra="forbid")

    category: str = Field(min_length=1)
    description: str = Field(min_length=1)
    products: list[ProductTemplate] = Field(min_length=1)


class ProductKnowledge(BaseModel):

    model_config = ConfigDict(extra="forbid")

    categories: list[CategoryKnowledge] = Field(min_length=1)