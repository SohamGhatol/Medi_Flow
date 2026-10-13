class OrderStatus:
    PENDING_REVIEW = "Pending Review"
    APPROVED = "Approved"
    PROCESSING = "Processing"
    OUT_FOR_DELIVERY = "Out for Delivery"
    DELIVERED = "Delivered"
    REJECTED = "Rejected"
    CANCELLED = "Cancelled"


class PrescriptionStatus:
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class PurchaseStatus:
    PENDING = "Pending"
    RECEIVED = "Received"
    CANCELLED = "Cancelled"


class BatchStatus:
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    DEPLETED = "DEPLETED"
    UNKNOWN_EXPIRY = "UNKNOWN_EXPIRY"


class Role:
    ADMIN = "Admin"
    MANAGER = "Manager"
    STAFF = "Staff"
