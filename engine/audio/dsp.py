"""Petits traitements audio PCM sans dépendance numérique supplémentaire."""
from __future__ import annotations

from array import array


def apply_echo_pcm16(raw: bytes, channels: int, sample_rate: int, delay_ms: int,
                     decay: float, repeats: int = 3) -> bytes:
    """Ajoute un écho simple à un flux PCM signé 16 bits little-endian.

    Le traitement est volontairement hors-ligne : il ne bloque pas la boucle audio.
    """
    if channels not in (1, 2) or sample_rate <= 0:
        raise ValueError("Format audio PCM non pris en charge.")
    if not isinstance(delay_ms, int) or isinstance(delay_ms, bool) or not 40 <= delay_ms <= 1000:
        raise ValueError("Le délai doit être compris entre 40 et 1000 ms.")
    if not 0.0 <= float(decay) <= 0.8:
        raise ValueError("La décroissance doit être comprise entre 0 et 0,8.")
    if not isinstance(repeats, int) or not 1 <= repeats <= 6:
        raise ValueError("Le nombre de répétitions doit être compris entre 1 et 6.")
    samples = array("h")
    samples.frombytes(raw)
    if samples.itemsize != 2 or len(samples) % channels:
        raise ValueError("Le flux doit être du PCM 16 bits entrelacé.")
    if __import__("sys").byteorder != "little":
        samples.byteswap()
    delay = max(1, round(sample_rate * delay_ms / 1000)) * channels
    output_length = len(samples) + delay * repeats
    output = [0] * output_length
    for index, value in enumerate(samples):
        output[index] = int(value)
    gain = float(decay)
    for repeat in range(1, repeats + 1):
        offset = delay * repeat
        for index, value in enumerate(samples):
            output[index + offset] += int(value * gain)
        gain *= float(decay)
    result = array("h", (max(-32768, min(32767, value)) for value in output))
    if __import__("sys").byteorder != "little":
        result.byteswap()
    return result.tobytes()
