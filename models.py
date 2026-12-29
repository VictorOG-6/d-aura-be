from datetime import UTC, datetime
from enum import StrEnum
from typing import Optional
from uuid import UUID, uuid4

from pwdlib import PasswordHash
from pydantic import EmailStr
from sqlalchemy import Column, DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlmodel import Field, Relationship, SQLModel

password_hash = PasswordHash.recommended()


class GoogleUser(SQLModel):
    sub: str
    email: EmailStr
    email_verified: bool = False
    name: str | None = None
    given_name: str | None = None
    family_name: str | None = None
    picture: str | None = None
    locale: str | None = None


class UserBase(SQLModel):
    name: str | None = Field(default=None)
    email: EmailStr = Field(unique=True, index=True)


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"
    STAFF = "staff"


class User(UserBase, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    hashed_password: str | None = None
    google_sub: str | None = Field(default=None, unique=True, index=True)
    profile_image_url: str | None = Field(default=None, max_length=500)
    cart: "Cart" = Relationship(back_populates="user")
    orders: list["Order"] = Relationship(back_populates="user")
    reviews: list["Review"] = Relationship(back_populates="user")
    total_orders: int = Field(default=0)
    total_spent: int = Field(default=0)
    total_reviews: int = Field(default=0)
    role: UserRole = Field(default=UserRole.USER)


class UserRead(UserBase):
    id: UUID
    profile_image_url: str | None = None
    created_at: datetime
    updated_at: datetime
    total_orders: int
    total_spent: int
    total_reviews: int
    role: UserRole


class UserSummary(SQLModel):
    id: UUID
    name: str | None = None
    email: EmailStr


class UserWithRelationsRead(UserRead):
    orders: list["OrderRead"] = Field(default_factory=list)
    reviews: list["ReviewRead"] = Field(default_factory=list)
    cart: Optional["CartRead"] = None


class UserCreate(UserBase):
    profile_image_url: str | None = Field(default=None)
    password: str


class UserUpdate(UserBase):
    name: str | None = Field(default=None, min_length=2)
    email: EmailStr | None = None
    profile_image_url: str | None = None
    password: str | None = Field(default=None, min_length=8, max_length=100)


class Login(SQLModel):
    username: str
    password: str


class Token(SQLModel):
    access_token: str
    token_type: str
    refresh_token: str


class TokenData(SQLModel):
    username: str | None = None
    user_id: str | None = None
    jti: str | None = None


class RefreshTokenRequest(SQLModel):
    refresh_token: str


class RefreshToken(SQLModel, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    user_id: UUID = Field(foreign_key="user.id", nullable=False)
    token: str = Field(unique=True, index=True)
    expires_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    revoked: bool = Field(default=False)


class AuthModel(SQLModel):
    user: UserRead
    access_token: str
    refresh_token: str
    token_type: str


class UserRegisterResponse(SQLModel):
    message: str
    user: UserRead


class ProductStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ProductSubVariantBase(SQLModel):
    size: str
    quantity: int = Field(ge=0)


class ProductSubVariant(ProductSubVariantBase, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    product_variant_id: UUID = Field(foreign_key="productvariant.id", nullable=False)
    product_variant: Optional["ProductVariant"] = Relationship(
        back_populates="sub_variants"
    )
    order_items: list["OrderItem"] = Relationship(back_populates="product_sub_variant")
    cart_items: list["CartItem"] = Relationship(back_populates="product_sub_variant")


class ProductSubVariantCreate(ProductSubVariantBase):
    pass


class ProductSubVariantRead(ProductSubVariantBase):
    id: UUID
    product_variant_id: UUID


class ProductVariantBase(SQLModel):
    name: str
    image_url: str
    color: str
    quantity: int = Field(ge=0)


class ProductVariant(ProductVariantBase, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    product_id: UUID = Field(foreign_key="product.id", nullable=False)
    product: Optional["Product"] = Relationship(back_populates="variants")
    sub_variants: list["ProductSubVariant"] = Relationship(
        back_populates="product_variant",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    order_items: list["OrderItem"] = Relationship(back_populates="product_variant")
    cart_items: list["CartItem"] = Relationship(back_populates="product_variant")


class ProductVariantCreate(ProductVariantBase):
    sub_variants: list[ProductSubVariantCreate] | None = None


class ProductVariantRead(ProductVariantBase):
    id: UUID
    product_id: UUID
    sub_variants: list["ProductSubVariantRead"] = Field(default_factory=list)


class ProductBase(SQLModel):
    name: str
    image_url: str
    price: int
    category: str
    description: str
    quantity: int = Field(default=0, ge=0)


class Product(ProductBase, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    slug: str = Field(index=True, unique=True)
    created_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    reviews: list["Review"] = Relationship(
        back_populates="product",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    total_reviews: int = Field(default=0)
    average_rating: int = Field(default=0)
    variants: list["ProductVariant"] = Relationship(
        back_populates="product",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    order_items: list["OrderItem"] = Relationship(back_populates="product")
    cart_items: list["CartItem"] = Relationship(
        back_populates="product",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )
    status: ProductStatus = Field(default=ProductStatus.DRAFT)


class ProductCreate(ProductBase):
    variants: list[ProductVariantCreate] | None = None
    status: ProductStatus = ProductStatus.DRAFT


class ProductRead(ProductBase):
    id: UUID
    slug: str
    created_at: datetime
    updated_at: datetime
    total_reviews: int
    average_rating: int
    variants: list["ProductVariantRead"]
    status: ProductStatus


class ProductUpdate(SQLModel):
    name: str | None = None
    image_url: str | None = None
    price: int | None = None
    category: str | None = None
    description: str | None = None
    quantity: int | None = Field(default=None, ge=0)
    variants: list[ProductVariantCreate] | None = None
    status: ProductStatus | None = None


class DashboardSummary(SQLModel):
    total_revenue: int
    revenue_change_percent: float | None = None
    total_orders: int
    orders_change_percent: float | None = None
    total_customers: int
    customers_change_percent: float | None = None
    total_products: int


class TopSellingProduct(SQLModel):
    product: ProductRead
    quantity_sold: int
    revenue: int


class ProductCategorySummary(SQLModel):
    category: str
    product_count: int


class OrderStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    FAILED = "failed"
    REFUND_PENDING = "refund_pending"
    REFUNDED = "refunded"
    COMPLETED = "completed"


class PaymentStatus(StrEnum):
    INITIALIZED = "initialized"
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    ABANDONED = "abandoned"
    REFUND_PENDING = "refund_pending"
    REFUNDED = "refunded"


class RefundStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    NEEDS_ATTENTION = "needs_attention"
    PROCESSED = "processed"
    FAILED = "failed"


class Order(SQLModel, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    public_id: str = Field(index=True, unique=True)
    created_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    order_items: list["OrderItem"] = Relationship(back_populates="order")
    total_price: int
    total_products: int
    user_id: UUID = Field(foreign_key="user.id", nullable=False)
    user: Optional["User"] = Relationship(back_populates="orders")
    payments: list["Payment"] = Relationship(back_populates="order")
    status: OrderStatus = Field(default=OrderStatus.PENDING)
    confirmed_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    completed_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    cancelled_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    refunded_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    inventory_committed_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    inventory_restored_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )


class OrderRead(SQLModel):
    id: UUID
    public_id: str
    created_at: datetime
    updated_at: datetime
    user_id: UUID
    user: "UserSummary"
    order_items: list["OrderItemRead"]
    total_price: int
    total_products: int
    status: OrderStatus
    confirmed_at: datetime | None = None
    completed_at: datetime | None = None
    cancelled_at: datetime | None = None
    refunded_at: datetime | None = None
    inventory_committed_at: datetime | None = None
    inventory_restored_at: datetime | None = None


class OrderStatusUpdate(SQLModel):
    status: OrderStatus


class Payment(SQLModel, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    order_id: UUID = Field(foreign_key="order.id", nullable=False, index=True)
    order: Optional["Order"] = Relationship(back_populates="payments")
    reference: str = Field(unique=True, index=True)
    provider_transaction_id: str | None = Field(default=None, index=True)
    amount_kobo: int
    currency: str = Field(default="NGN", max_length=3)
    status: PaymentStatus = Field(default=PaymentStatus.INITIALIZED)
    access_code: str | None = None
    authorization_url: str | None = None
    paid_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    refunds: list["Refund"] = Relationship(back_populates="payment")


class PaymentRead(SQLModel):
    id: UUID
    order_id: UUID
    reference: str
    amount_kobo: int
    currency: str
    status: PaymentStatus
    authorization_url: str | None = None
    paid_at: datetime | None = None


class CheckoutRead(SQLModel):
    order: OrderRead
    payment: PaymentRead


class Refund(SQLModel, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    payment_id: UUID = Field(foreign_key="payment.id", nullable=False, unique=True)
    payment: Optional["Payment"] = Relationship(back_populates="refunds")
    provider_refund_id: str | None = Field(default=None, index=True)
    amount_kobo: int
    status: RefundStatus = Field(default=RefundStatus.PENDING)
    processed_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )


class WebhookEvent(SQLModel, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    fingerprint: str = Field(unique=True, index=True)
    event_type: str = Field(index=True)
    processed_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class OrderItem(SQLModel, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    order_id: UUID = Field(foreign_key="order.id", nullable=False)
    order: Optional["Order"] = Relationship(back_populates="order_items")
    product_id: UUID = Field(foreign_key="product.id", nullable=False)
    product: Optional["Product"] = Relationship(back_populates="order_items")
    product_variant_id: UUID | None = Field(
        default=None,
        foreign_key="productvariant.id",
    )
    product_variant: Optional["ProductVariant"] = Relationship(
        back_populates="order_items"
    )
    product_sub_variant_id: UUID | None = Field(
        default=None,
        foreign_key="productsubvariant.id",
    )
    product_sub_variant: Optional["ProductSubVariant"] = Relationship(
        back_populates="order_items"
    )
    quantity: int = Field(default=1, ge=1)
    price_at_purchase: int


class OrderItemRead(SQLModel):
    id: UUID
    created_at: datetime
    updated_at: datetime
    order_id: UUID
    product_id: UUID
    product: "ProductRead"
    product_variant_id: UUID | None = None
    product_variant: Optional["ProductVariantRead"] = None
    product_sub_variant_id: UUID | None = None
    product_sub_variant: Optional["ProductSubVariantRead"] = None
    quantity: int
    price_at_purchase: int


class Cart(SQLModel, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    user_id: UUID = Field(foreign_key="user.id", nullable=False)
    user: Optional["User"] = Relationship(back_populates="cart")
    items: list["CartItem"] = Relationship(back_populates="cart")
    total_price: int
    total_products: int


class CartRead(SQLModel):
    id: UUID
    created_at: datetime
    updated_at: datetime
    user_id: UUID
    user: "UserRead"
    items: list["CartItemRead"]
    total_price: int
    total_products: int


class CartItemBase(SQLModel):
    quantity: int = Field(default=1, ge=1)


class CartItem(CartItemBase, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    cart_id: UUID = Field(foreign_key="cart.id", nullable=False)
    cart: Optional["Cart"] = Relationship(back_populates="items")
    product_id: UUID = Field(foreign_key="product.id", nullable=False)
    product: Optional["Product"] = Relationship(back_populates="cart_items")
    product_variant_id: UUID | None = Field(
        default=None,
        foreign_key="productvariant.id",
    )
    product_variant: Optional["ProductVariant"] = Relationship(
        back_populates="cart_items"
    )
    product_sub_variant_id: UUID | None = Field(
        default=None,
        foreign_key="productsubvariant.id",
    )
    product_sub_variant: Optional["ProductSubVariant"] = Relationship(
        back_populates="cart_items"
    )
    total_price: int


class CartItemCreate(CartItemBase):
    product_id: UUID
    product_variant_id: UUID | None = None
    product_sub_variant_id: UUID | None = None


class CartItemUpdate(SQLModel):
    quantity: int | None = Field(default=None, ge=1)


class CartItemRead(CartItemBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    cart_id: UUID
    product_id: UUID
    product: "ProductRead"
    product_variant_id: UUID | None = None
    product_variant: Optional["ProductVariantRead"] = None
    product_sub_variant_id: UUID | None = None
    product_sub_variant: Optional["ProductSubVariantRead"] = None
    total_price: int


class ReviewBase(SQLModel):
    rating: int
    comment: str


class Review(ReviewBase, table=True):
    id: UUID | None = Field(
        default_factory=uuid4,
        sa_column=Column(
            PG_UUID(as_uuid=True), primary_key=True, unique=True, nullable=False
        ),
    )
    created_at: datetime = Field(
        default_factory=datetime.now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=func.now()),
    )
    user_id: UUID = Field(foreign_key="user.id", nullable=False)
    user: Optional["User"] = Relationship(back_populates="reviews")
    product_id: UUID = Field(foreign_key="product.id", nullable=False)
    product: Optional["Product"] = Relationship(back_populates="reviews")


class ReviewCreate(ReviewBase):
    product_id: UUID


class ReviewRead(ReviewBase):
    id: UUID
    created_at: datetime
    updated_at: datetime
    user_id: UUID
    product_id: UUID
    product: "ProductRead"
    user: "UserRead"


class ReviewUpdate(SQLModel):
    rating: int | None = None
    comment: str | None = None

