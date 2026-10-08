"""Compatibility alias for earlier DEV scripts; normal local assembly uses product_runtime."""

from pib.bootstrap.product_runtime import compose_product_runtime as compose_product_pilot

__all__ = ["compose_product_pilot"]
