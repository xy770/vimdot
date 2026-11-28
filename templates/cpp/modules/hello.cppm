export module hello;

import std;

export namespace hello {

constexpr int square(int x) noexcept { return x * x; }

void greet(const std::string& who);

} // namespace hello
