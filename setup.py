"""
餐饮模拟系统安装配置
Setup configuration for Restaurant Simulation System
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="restaurant-simulation",
    version="1.0.0",
    author="Restaurant Simulation Team",
    author_email="team@restaurant-simulation.com",
    description="一个完整的餐厅运营仿真系统",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/restaurant-simulation",
    packages=find_packages(where=["src"]),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.10",
    install_requires=[
        "simpy>=4.0.1",
        "sqlalchemy>=2.0.0",
        "numpy>=1.24.0",
        "pandas>=2.0.0",
        "networkx>=3.1",
        "pytest>=7.4.0",
    ],
    extras_require={
        "dev": [
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.4.0",
        ],
        "visualization": [
            "matplotlib>=3.7.0",
            "seaborn>=0.12.0",
        ],
        "postgres": [
            "psycopg2-binary>=2.9.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "restaurant-sim=src.main:main",
        ],
    },
)
