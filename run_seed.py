#!/usr/bin/env python
"""Script para ejecutar seeding desde Python"""
import sys
import os

# Agregar al path
sys.path.insert(0, os.path.dirname(__file__))

# Ejecutar seed
if __name__ == '__main__':
    import seed_clinica
