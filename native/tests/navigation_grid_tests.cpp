#include "horror/navigation_grid.hpp"

#include <cassert>
#include <stdexcept>

int main() {
    using horror::GridCell;
    using horror::NavigationGrid;
    using horror::NavigationOptions;

    NavigationGrid grid(8, 8);
    auto path = grid.find_path({0, 0}, {7, 7});
    assert(!path.empty());
    assert((path.back() == GridCell{7, 7}));

    grid.set_blocked({1, 0});
    grid.set_blocked({0, 1});
    auto no_corner_cut = grid.find_path({0, 0}, {1, 1});
    assert(no_corner_cut.empty());

    grid.clear();
    grid.set_blocked({3, 3});
    path = grid.find_path({0, 3}, {7, 3});
    assert(!path.empty());
    for (const auto cell : path) assert((cell != GridCell{3, 3}));

    path = grid.find_path({0, 0}, {7, 7}, NavigationOptions{false, true, 1.41421356F});
    assert(!path.empty());
    assert((path.back() == GridCell{7, 7}));

    assert(grid.find_path({2, 2}, {2, 2}).empty());
    assert(grid.find_path({-1, 0}, {2, 2}).empty());

    bool rejected = false;
    try { NavigationGrid invalid(0, 8); }
    catch (const std::invalid_argument&) { rejected = true; }
    assert(rejected);
    return 0;
}
