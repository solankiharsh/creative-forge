"""
HTTP client factory and manager

This module provides a unified HTTP client creation and management function, supporting httpx and aiohttp libraries:
- Automatic SSL certificate verification
- Connection pool management and timeout control
- Support for synchronous and asynchronous clients
- Support for proxy environment variables (trust_env=True)

Usage guide:
1. httpx client:
   async with HttpClient.create() as client:
       response = await client.get("https://api.example.com/data")

2. aiohttp client:
   async with HttpClient.create_aiohttp() as session:
       async with session.get("https://api.example.com/data") as response:
           data = await response.json()

3. Synchronous request: Use HttpClient.create_sync()
   with HttpClient.create_sync() as client:
       response = client.get("https://api.example.com/data")
"""

import ssl
import certifi
import httpx
from typing import Optional, Dict, Any, AsyncGenerator, Generator
from contextlib import asynccontextmanager, contextmanager
import aiohttp


class HttpClient:
    """HTTP client factory and manager"""

    _ssl_context: Optional[ssl.SSLContext] = None

    @classmethod
    def _get_ssl_context(cls) -> ssl.SSLContext:
        """Get cached SSL context"""
        if cls._ssl_context is None:
            try:
                cls._ssl_context = ssl.create_default_context(cafile=certifi.where())
            except Exception as e:
                print(f"⚠️ Failed to create SSL context with certifi: {e}")
                cls._ssl_context = ssl.create_default_context()
        return cls._ssl_context

    @classmethod
    def _get_client_config(cls, **kwargs: Any) -> Dict[str, Any]:
        """Get httpx client configuration"""

        config = {
            'verify': cls._get_ssl_context(),
            'timeout': 300,
            'follow_redirects': True,
            'limits': httpx.Limits(
                max_keepalive_connections=5,
                max_connections=200,
                keepalive_expiry=30,
            ),
            **kwargs,
        }

        return config

    @classmethod
    def _get_aiohttp_config(
        cls, trust_env: bool = True, **kwargs: Any
    ) -> Dict[str, Any]:
        """Get aiohttp client configuration"""
        config = {
            'connector': aiohttp.TCPConnector(
                ssl=cls._get_ssl_context(),
                limit=200,
                limit_per_host=50,
                keepalive_timeout=0,
            ),
            'timeout': aiohttp.ClientTimeout(total=300),
            'trust_env': trust_env,  # Enable environment variable proxy support
            **kwargs,
        }

        return config

    # ========== Factory methods ==========

    @classmethod
    @asynccontextmanager
    async def create(
        cls, url: Optional[str] = None, **kwargs: Any
    ) -> AsyncGenerator[httpx.AsyncClient, None]:
        """Create asynchronous client context manager"""
        config = cls._get_client_config(**kwargs)
        client = httpx.AsyncClient(**config)
        try:
            yield client
        finally:
            await client.aclose()

    @classmethod
    @contextmanager
    def create_sync(
        cls, url: Optional[str] = None, **kwargs: Any
    ) -> Generator[httpx.Client, None, None]:
        """Create synchronous client context manager"""
        config = cls._get_client_config(**kwargs)
        client = httpx.Client(**config)
        try:
            yield client
        finally:
            client.close()

    @classmethod
    def create_async_client(cls, **kwargs: Any) -> httpx.AsyncClient:
        """Create asynchronous client directly (need to be manually closed)"""
        config = cls._get_client_config(**kwargs)
        return httpx.AsyncClient(**config)

    @classmethod
    def create_sync_client(cls, **kwargs: Any) -> httpx.Client:
        """Create synchronous client directly (need to be manually closed)"""
        config = cls._get_client_config(**kwargs)
        return httpx.Client(**config)

    # ========== aiohttp factory methods ==========
    @classmethod
    @asynccontextmanager
    async def create_aiohttp(
        cls, trust_env: bool = True, **kwargs: Any
    ) -> AsyncGenerator['aiohttp.ClientSession', None]:
        """Create aiohttp client context manager

        Args:
            trust_env: Whether to trust environment variable proxy settings (HTTP_PROXY, HTTPS_PROXY, etc.)
            **kwargs: Other aiohttp.ClientSession parameters
        """
        config = cls._get_aiohttp_config(trust_env=trust_env, **kwargs)
        session = aiohttp.ClientSession(**config)
        try:
            yield session
        finally:
            await session.close()

    @classmethod
    def create_aiohttp_client(
        cls, trust_env: bool = True, **kwargs: Any
    ) -> 'aiohttp.ClientSession':
        """Create aiohttp client directly (need to be manually closed)

        Args:
            trust_env: Whether to trust environment variable proxy settings (HTTP_PROXY, HTTPS_PROXY, etc.)
            **kwargs: Other aiohttp.ClientSession parameters
        """
        config = cls._get_aiohttp_config(trust_env=trust_env, **kwargs)
        return aiohttp.ClientSession(**config)
