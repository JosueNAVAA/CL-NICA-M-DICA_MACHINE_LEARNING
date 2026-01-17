#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Ejecutar seed_clinica.py"""

import sys
import os

# Configurar encoding
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Agregar proyecto al path
sys.path.insert(0, os.path.dirname(__file__))

# Importar y ejecutar seed
from seed_clinica import *

if __name__ == '__main__':
    print("\n🔄 Iniciando proceso de seeding...")
    main()
    print("\n✅ Seeding completado exitosamente!")
