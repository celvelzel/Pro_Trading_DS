"""Thin cross-MAS routing; domain drivers are injected by application assembly."""
from .router import CrossMASRequest, CrossMASResponse, CrossMASRouter

__all__ = ['CrossMASRouter', 'CrossMASRequest', 'CrossMASResponse']
