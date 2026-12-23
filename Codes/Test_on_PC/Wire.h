#pragma once
struct TwoWire { void begin(int, int) {} void setClock(long) {} };
inline TwoWire Wire;
