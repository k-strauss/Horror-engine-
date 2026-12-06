#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

namespace horror {

struct GridCell {
    int x{};
    int z{};
    friend bool operator==(const GridCell&, const GridCell&) = default;
};

struct NavigationOptions {
    bool allow_diagonal{true};
    bool prevent_corner_cutting{true};
    float diagonal_cost{1.41421356237F};
};

class NavigationGrid {
public:
    NavigationGrid(int width, int depth);

    [[nodiscard]] int width() const noexcept { return width_; }
    [[nodiscard]] int depth() const noexcept { return depth_; }
    [[nodiscard]] bool contains(GridCell cell) const noexcept;
    [[nodiscard]] bool is_blocked(GridCell cell) const;
    [[nodiscard]] float traversal_cost(GridCell cell) const;
    void set_blocked(GridCell cell, bool blocked = true);
    void set_cost(GridCell cell, float cost);
    void clear() noexcept;

    // Returns cells after start, including goal. Empty means no path or start == goal.
    [[nodiscard]] std::vector<GridCell> find_path(
        GridCell start, GridCell goal,
        NavigationOptions options = {}) const;

private:
    [[nodiscard]] std::size_t index(GridCell cell) const noexcept;
    int width_;
    int depth_;
    std::vector<std::uint8_t> blocked_;
    std::vector<float> traversal_costs_;
};

} // namespace horror
