"""Valida a matriz de versões do ambiente de Machine Learning.

Não testa regras do projeto: garante que TensorFlow/Keras, NumPy, pandas e o
Record Linkage Toolkit funcionam juntos antes das fases de dataset e modelagem.
"""

from pathlib import Path

import keras
import numpy as np
import pandas as pd
from recordlinkage.datasets import load_febrl1


def test_febrl1_loads_with_known_links() -> None:
    records, links = load_febrl1(return_links=True)

    assert isinstance(records, pd.DataFrame)
    assert len(records) == 1000
    assert len(links) == 500


def test_keras_model_roundtrip_in_keras_format(tmp_path: Path) -> None:
    keras.utils.set_random_seed(42)
    model = keras.Sequential(
        [
            keras.Input(shape=(3,)),
            keras.layers.Dense(4, activation="relu"),
            keras.layers.Dense(1, activation="sigmoid"),
        ]
    )
    features = np.random.default_rng(42).random((8, 3), dtype=np.float32)

    model_path = tmp_path / "model.keras"
    model.save(model_path)
    reloaded = keras.models.load_model(model_path)

    assert isinstance(reloaded, keras.Model)
    np.testing.assert_allclose(np.asarray(model(features)), np.asarray(reloaded(features)))
