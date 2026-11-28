module hello;

import std;

namespace hello {

void greet(const std::string& who) {
    std::println("hello, {}! square(7) = {}", who, square(7));
}

} // namespace hello
