"""Empeche la mise en veille tant que ce script tourne (2 h max). Ne modifie aucun reglage Windows."""
import ctypes, time
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
time.sleep(2 * 3600)
ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
