"""
Watchlist API Router
Endpoints for managing the persistent watchlist.
"""

from fastapi import APIRouter, HTTPException
from pathlib import Path

from api.models.watchlist import (
    WatchlistResponse,
    AddSymbolRequest,
    RemoveSymbolRequest,
    UpdateGroupsRequest,
    UpdateTagsRequest,
    BulkAddSymbolsRequest,
)
from lobster_quant.src.data.models import Watchlist
from lobster_quant.src.storage.watchlist_store import WatchlistStore

router = APIRouter()

# Data file path
WATCHLIST_FILE = Path(__file__).parent.parent.parent / "data" / "watchlist.json"


def _store() -> WatchlistStore:
    """Return the store that owns the watchlist file."""

    return WatchlistStore(WATCHLIST_FILE)


@router.get("/", response_model=WatchlistResponse)
async def get_watchlist():
    """Get the current watchlist."""
    store = _store()
    watchlist = store.load()

    # Migration: if symbols exist but groups are empty, create a 'Default' group
    if watchlist.symbols and not watchlist.groups:
        watchlist = store.add_default_group(watchlist)
        
    return WatchlistResponse(
        symbols=watchlist.symbols,
        groups=watchlist.groups,
        tags=watchlist.tags,
    )


@router.post("/symbols", response_model=WatchlistResponse)
async def add_symbol(request: AddSymbolRequest):
    """Add a symbol to the watchlist."""
    store = _store()
    watchlist = store.load()
    symbol = request.symbol.upper()
    
    if symbol not in watchlist.symbols:
        watchlist.symbols.append(symbol)
        store.save(watchlist)
    
    return WatchlistResponse(
        symbols=watchlist.symbols,
        groups=watchlist.groups,
        tags=watchlist.tags,
    )


@router.post("/symbols/bulk", response_model=WatchlistResponse)
async def bulk_add_symbols(request: BulkAddSymbolsRequest):
    """Add multiple symbols to the watchlist and optionally a group."""
    store = _store()
    watchlist = store.load()
    new_symbols = [s.upper() for s in request.symbols if s.strip()]
    
    # Add to master symbols list
    for symbol in new_symbols:
        if symbol not in watchlist.symbols:
            watchlist.symbols.append(symbol)
            
    # Add to group if specified
    if request.group:
        group_name = request.group
        if group_name not in watchlist.groups:
            watchlist.groups[group_name] = []
        
        current_group = set(watchlist.groups[group_name])
        for symbol in new_symbols:
            if symbol not in current_group:
                watchlist.groups[group_name].append(symbol)
                
    store.save(watchlist)
    
    return WatchlistResponse(
        symbols=watchlist.symbols,
        groups=watchlist.groups,
        tags=watchlist.tags,
    )


@router.delete("/symbols/{symbol}", response_model=WatchlistResponse)
async def remove_symbol(symbol: str):
    """Remove a symbol from the watchlist."""
    store = _store()
    watchlist = store.load()
    symbol = symbol.upper()
    
    if symbol in watchlist.symbols:
        watchlist.symbols.remove(symbol)
        # Also remove from groups and tags
        for group_name in watchlist.groups:
            watchlist.groups[group_name] = [
                s for s in watchlist.groups[group_name] if s != symbol
            ]
        if symbol in watchlist.tags:
            del watchlist.tags[symbol]
        store.save(watchlist)
    
    return WatchlistResponse(
        symbols=watchlist.symbols,
        groups=watchlist.groups,
        tags=watchlist.tags,
    )


@router.put("/groups", response_model=WatchlistResponse)
async def update_groups(request: UpdateGroupsRequest):
    """Update watchlist groups."""
    store = _store()
    watchlist = store.load()
    watchlist.groups = request.groups
    store.save(watchlist)
    return WatchlistResponse(
        symbols=watchlist.symbols,
        groups=watchlist.groups,
        tags=watchlist.tags,
    )


@router.put("/tags", response_model=WatchlistResponse)
async def update_tags(request: UpdateTagsRequest):
    """Update watchlist tags."""
    store = _store()
    watchlist = store.load()
    watchlist.tags = request.tags
    store.save(watchlist)
    return WatchlistResponse(
        symbols=watchlist.symbols,
        groups=watchlist.groups,
        tags=watchlist.tags,
    )


@router.delete("/", response_model=WatchlistResponse)
async def clear_watchlist():
    """Clear the entire watchlist."""
    store = _store()
    watchlist = Watchlist()
    store.save(watchlist)
    return WatchlistResponse(
        symbols=watchlist.symbols,
        groups=watchlist.groups,
        tags=watchlist.tags,
    )
