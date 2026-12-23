#pragma once
#include <string>
struct Preferences {
  std::string data;
  void   begin(const char *) {}
  size_t getBytes(const char *, void *p, size_t n) { if (data.size() != n) return 0; memcpy(p, data.data(), n); return n; }
  void   putBytes(const char *, const void *p, size_t n) { data.assign((const char *)p, n); }
};
