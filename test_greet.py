import pytest
from greet import greet


def test_greet_world():
    assert greet("World") == "Hello, World!"


def test_greet_alice():
    assert greet("Alice") == "Hello, Alice!"


def test_greet_empty():
    assert greet("") == "Hello, !"