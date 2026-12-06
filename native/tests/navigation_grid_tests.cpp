#include "horror/navigation_grid.hpp"

#include <cmath>
#include <stdexcept>
#include <string>

namespace {
void require(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
}

int main() {
    using horror::GridCell;
    using horror::NavigationGrid;
    using horror::NavigationOptions;

    NavigationGrid grid(8, 8);
    auto path = grid.find_path({0, 0}, {7, 7});
    require(!path.empty() && path.back() == GridCell{7, 7}, "diagonal path reaches goal");

    grid.set_blocked({1, 0});
    grid.set_blocked({0, 1});
    require(grid.find_path({0, 0}, {1, 1}).empty(), "corner cutting is prevented");
    path = grid.find_path({0, 0}, {1, 1}, NavigationOptions{true, false, 1.41421356F});
    require(path.size() == 1, "corner cutting can be explicitly allowed");
    grid.clear();
    path = grid.find_path({0, 0}, {1, 1}, NavigationOptions{true, true, 3.0F});
    require(path.size() == 2, "expensive diagonals use the cardinal route");

    grid.clear();
    grid.set_blocked({3, 3});
    path = grid.find_path({0, 3}, {7, 3}, NavigationOptions{false, true, 1.41421356F});
    require(!path.empty(), "four-direction path exists");
    for (const auto cell : path) require(cell != GridCell{3, 3}, "path avoids obstacle");

    NavigationGrid weighted(5, 3);
    for (int x = 1; x <= 3; ++x) weighted.set_cost({x, 1}, 20.0F);
    path = weighted.find_path({0, 1}, {4, 1}, NavigationOptions{false, true, 1.41421356F});
    require(!path.empty(), "weighted route exists");
    for (const auto cell : path) {
        require(!(cell.z == 1 && cell.x >= 1 && cell.x <= 3),
                "path avoids expensive terrain");
    }

    require(grid.find_path({2, 2}, {2, 2}).empty(), "same cell returns empty path");
    require(grid.find_path({-1, 0}, {2, 2}).empty(), "outside start rejected");

    bool rejected = false;
    try { NavigationGrid invalid(0, 8); }
    catch (const std::invalid_argument&) { rejected = true; }
    require(rejected, "invalid dimensions rejected");

    rejected = false;
    try { weighted.set_cost({1, 1}, 0.5F); }
    catch (const std::invalid_argument&) { rejected = true; }
    require(rejected, "invalid traversal cost rejected");

    return 0;
}
