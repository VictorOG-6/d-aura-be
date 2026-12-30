import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, func
from sqlalchemy.orm import selectinload
from sqlmodel import col, select

from database import SessionDep
from models import (
    OrderItem,
    Product,
    ProductCategorySummary,
    ProductCreate,
    ProductRead,
    ProductSize,
    ProductStatus,
    ProductUpdate,
    ProductVariant,
    ProductVariantCreate,
    User,
)
from services.access_token import get_current_admin

router = APIRouter(prefix="/product", tags=["Products"])


def slugify_product_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "product"


def generate_unique_product_slug(
    session: SessionDep, name: str, product_id: str | None = None
) -> str:
    base_slug = slugify_product_name(name)
    slug = base_slug
    suffix = 1

    while True:
        statement = select(Product).where(Product.slug == slug)
        if product_id is not None:
            statement = statement.where(Product.id != product_id)

        existing_product = session.exec(statement).first()
        if not existing_product:
            return slug

        suffix += 1
        slug = f"{base_slug}-{suffix}"


def validate_product_variants(variants: list[ProductVariantCreate]) -> None:
    if not variants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one size variant is required",
        )
    sizes = [variant.size for variant in variants]
    if len(sizes) != len(set(sizes)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Each selected size can only appear once on a product",
        )


def build_product_variant(variant: ProductVariantCreate) -> ProductVariant:
    return ProductVariant(**variant.model_dump())


def parse_product_size_filter(
    size: Annotated[
        list[str] | None,
        Query(
            description=(
                "Filter products that offer at least one of these sizes. "
                "Pass once (e.g. size=m), repeat the param (size=m&size=l), "
                "or comma-separate values (size=m,l)."
            ),
        ),
    ] = None,
) -> list[ProductSize]:
    if not size:
        return []

    raw_parts: list[str] = []
    for entry in size:
        raw_parts.extend(
            part.strip().lower() for part in entry.split(",") if part.strip()
        )

    parsed: list[ProductSize] = []
    seen: set[ProductSize] = set()
    for value in raw_parts:
        try:
            product_size = ProductSize(value)
        except ValueError as exc:
            allowed = ", ".join(member.value for member in ProductSize)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid size {value!r}. Allowed values: {allowed}",
            ) from exc
        if product_size not in seen:
            seen.add(product_size)
            parsed.append(product_size)
    return parsed


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(
    product: ProductCreate,
    session: SessionDep,
    current_admin: User = Depends(get_current_admin),
):
    variants_data = product.variants
    validate_product_variants(variants_data)
    product_data = product.model_dump(exclude={"variants"})
    product_data["slug"] = generate_unique_product_slug(session, product.name)
    product_data["quantity"] = sum(variant.quantity for variant in variants_data)

    new_product = Product(**product_data)
    new_product.variants = [build_product_variant(variant) for variant in variants_data]
    session.add(new_product)

    session.commit()
    session.refresh(new_product)
    return new_product


@router.get("", response_model=list[ProductRead])
def get_products(
    session: SessionDep,
    name: str | None = Query(
        None, description="Filter products by name (partial match)"
    ),
    category: str | None = Query(
        None, description="Filter products by category (partial match)"
    ),
    status: ProductStatus | None = Query(None, description="Filter products by status"),
    size: list[ProductSize] = Depends(parse_product_size_filter),
    page: int = Query(1, description="Page number", ge=1),
    page_size: int = Query(10, description="Number of items per page", ge=1, le=100),
):
    statement = select(Product).options(selectinload(Product.variants))

    if name:
        statement = statement.where(col(Product.name).contains(name))

    if category:
        statement = statement.where(Product.category == category)

    if status:
        statement = statement.where(Product.status == status)

    if size:
        size_values = [product_size.value for product_size in size]
        statement = statement.where(
            exists(
                select(ProductVariant.id).where(
                    ProductVariant.product_id == Product.id,
                    col(ProductVariant.size).in_(size_values),
                )
            )
        )

    offset = (page - 1) * page_size
    statement = statement.offset(offset).limit(page_size)

    products = session.exec(statement).all()
    return products


@router.get("/sizes", response_model=list[ProductSize])
def list_product_sizes():
    """Predefined sizes the frontend can offer when creating product inventory."""
    return list(ProductSize)


@router.get("/sizes/active", response_model=list[ProductSize])
def list_active_product_sizes(
    session: SessionDep,
    category: str | None = Query(
        None, description="Only sizes from products in this category"
    ),
    in_stock_only: bool = Query(
        False,
        description="If true, only include sizes with variant quantity greater than zero",
    ),
    status: ProductStatus = Query(
        ProductStatus.PUBLISHED,
        description="Only sizes from products with this status",
    ),
):
    """Sizes that exist on at least one product (for customer-facing filters)."""
    statement = (
        select(ProductVariant.size)
        .join(Product, Product.id == ProductVariant.product_id)
        .where(Product.status == status)
        .distinct()
    )
    if category:
        statement = statement.where(Product.category == category)
    if in_stock_only:
        statement = statement.where(ProductVariant.quantity > 0)

    size_values = session.exec(statement).all()
    active: set[ProductSize] = set()
    for size_value in size_values:
        try:
            active.add(ProductSize(size_value))
        except ValueError:
            continue

    return [size for size in ProductSize if size in active]


@router.get("/categories/summary", response_model=list[ProductCategorySummary])
def get_product_categories_summary(
    session: SessionDep,
    status: ProductStatus | None = Query(None, alias="status"),
):
    statement = (
        select(Product.category, func.count(Product.id))
        .group_by(Product.category)
        .order_by(Product.category)
    )

    if status:
        statement = statement.where(Product.status == status)

    categories = session.exec(statement).all()
    return [
        ProductCategorySummary(category=category, product_count=count)
        for category, count in categories
    ]


@router.get("/{product_id}", response_model=ProductRead)
def get_product_by_id(product_id: str, session: SessionDep):
    product = session.exec(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.variants))
    ).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )
    return product


@router.put(
    "/{product_id}", response_model=ProductRead, status_code=status.HTTP_202_ACCEPTED
)
def update_product(
    product_id: str,
    product_update: ProductUpdate,
    session: SessionDep,
    current_admin: User = Depends(get_current_admin),
):
    updated_product = session.exec(
        select(Product).where(Product.id == product_id)
    ).first()
    if not updated_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    product_data = product_update.model_dump(exclude_unset=True, exclude={"variants"})
    if product_data.get("name") is not None:
        product_data["slug"] = generate_unique_product_slug(
            session, product_data["name"], product_id
        )

    if product_update.variants:
        product_data["quantity"] = sum(
            variant.quantity for variant in product_update.variants
        )
    elif product_update.variants is None and updated_product.variants:
        product_data["quantity"] = sum(
            variant.quantity for variant in updated_product.variants
        )

    updated_product.sqlmodel_update(product_data)

    if product_update.variants is not None:
        validate_product_variants(product_update.variants)
        updated_product.variants.clear()
        updated_product.variants.extend(
            build_product_variant(variant) for variant in product_update.variants
        )

    session.commit()
    session.refresh(updated_product)
    return updated_product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: str,
    session: SessionDep,
    current_admin: User = Depends(get_current_admin),
):
    product = session.exec(select(Product).where(Product.id == product_id)).first()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    has_orders = session.exec(
        select(OrderItem.id).where(OrderItem.product_id == product_id)
    ).first()

    if has_orders:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This product has existing orders and cannot be deleted. "
                "Archive it instead."
            ),
        )

    session.delete(product)
    session.commit()

    return None