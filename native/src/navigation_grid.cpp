#include "horror/navigation_grid.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <queue>
#include <stdexcept>

namespace horror {
namespace {

struct OpenNode {
    float score;
    float cost;
    GridCell cell;
};

struct LowestScoreFirst {
    bool operator()(const OpenNode& a, const OpenNode& b) const noexcept {
        if (a.score != b.score) return a.score > b.score;
        if (a.cost != b.cost) return a.cost > b.cost;
        if (a.cell.z != b.cell.z) return a.cell.z > b.cell.z;
        return a.cell.x > b.cell.x;
    }
};

float heuristic(GridCell a, GridCell b, bool diagonal, float diagonal_cost) {
    const auto dx = static_cast<float>(std::abs(a.x - b.x));
    const auto dz = static_cast<float>(std::abs(a.z - b.z));
    if (!diagonal) return dx + dz;
    const auto effective_diagonal_cost = std::min(diagonal_cost, 2.0F);
    const auto diagonal_steps = std::min(dx, dz);
    const auto straight_steps = std::max(dx, dz) - diagonal_steps;
    return diagonal_steps * effective_diagonal_cost + straight_steps;
}

} // namespace

NavigationGrid::NavigationGrid(int width, int depth)
    : width_(width), depth_(depth) {
    if (width <= 0 || depth <= 0 || width > 4096 || depth > 4096) {
        throw std::invalid_argument("Navigation grid dimensions must be in [1, 4096]");
    }
    const auto count = static_cast<std::size_t>(width) * static_cast<std::size_t>(depth);
    if (count > 16'777'216U) {
        throw std::invalid_argument("Navigation grid is too large");
    }
    blocked_.resize(count, 0);
    traversal_costs_.resize(count, 1.0F);
}

bool NavigationGrid::contains(GridCell cell) const noexcept {
    return cell.x >= 0 && cell.z >= 0 && cell.x < width_ && cell.z < depth_;
}

std::size_t NavigationGrid::index(GridCell cell) const noexcept {
    return static_cast<std::size_t>(cell.z) * static_cast<std::size_t>(width_)
         + static_cast<std::size_t>(cell.x);
}

bool NavigationGrid::is_blocked(GridCell cell) const {
    if (!contains(cell)) throw std::out_of_range("Navigation cell is outside the grid");
    return blocked_[index(cell)] != 0;
}

float NavigationGrid::traversal_cost(GridCell cell) const {
    if (!contains(cell)) throw std::out_of_range("Navigation cell is outside the grid");
    return traversal_costs_[index(cell)];
}

void NavigationGrid::set_blocked(GridCell cell, bool blocked) {
    if (!contains(cell)) throw std::out_of_range("Navigation cell is outside the grid");
    blocked_[index(cell)] = blocked ? 1 : 0;
}

void NavigationGrid::set_cost(GridCell cell, float cost) {
    if (!contains(cell)) throw std::out_of_range("Navigation cell is outside the grid");
    if (!std::isfinite(cost) || cost < 1.0F || cost > 1000.0F) {
        throw std::invalid_argument("Traversal cost must be finite and in [1, 1000]");
    }
    traversal_costs_[index(cell)] = cost;
}

void NavigationGrid::clear() noexcept {
    std::fill(blocked_.begin(), blocked_.end(), std::uint8_t{0});
    std::fill(traversal_costs_.begin(), traversal_costs_.end(), 1.0F);
}

std::vector<GridCell> NavigationGrid::find_path(
    GridCell start, GridCell goal, NavigationOptions options) const {
    if (!contains(start) || !contains(goal) || is_blocked(start) || is_blocked(goal)) {
        return {};
    }
    if (!std::isfinite(options.diagonal_cost) || options.diagonal_cost < 1.0F ||
        options.diagonal_cost > 1000.0F) {
        throw std::invalid_argument("Diagonal cost must be finite and in [1, 1000]");
    }
    if (start == goal) return {};

    const auto count = blocked_.size();
    const auto infinity = std::numeric_limits<float>::infinity();
    std::vector<float> costs(count, infinity);
    std::vector<std::size_t> parents(count, count);
    std::vector<std::uint8_t> closed(count, 0);
    std::priority_queue<OpenNode, std::vector<OpenNode>, LowestScoreFirst> open;

    const auto start_index = index(start);
    const auto goal_index = index(goal);
    costs[start_index] = 0.0F;
    open.push({heuristic(start, goal, options.allow_diagonal, options.diagonal_cost), 0.0F, start});

    constexpr int offsets[8][2] = {
        {1, 0}, {-1, 0}, {0, 1}, {0, -1},
        {1, 1}, {1, -1}, {-1, 1}, {-1, -1}
    };

    while (!open.empty()) {
        const auto current = open.top();
        open.pop();
        const auto current_index = index(current.cell);
        if (closed[current_index] || current.cost > costs[current_index]) continue;
        if (current_index == goal_index) {
            std::vector<GridCell> path;
            auto cursor = goal_index;
            while (cursor != start_index) {
                const auto x = static_cast<int>(cursor % static_cast<std::size_t>(width_));
                const auto z = static_cast<int>(cursor / static_cast<std::size_t>(width_));
                path.push_back({x, z});
                cursor = parents[cursor];
                if (cursor >= count) return {};
            }
            std::reverse(path.begin(), path.end());
            return path;
        }
        closed[current_index] = 1;

        const int directions = options.allow_diagonal ? 8 : 4;
        for (int i = 0; i < directions; ++i) {
            const GridCell next{current.cell.x + offsets[i][0], current.cell.z + offsets[i][1]};
            if (!contains(next) || is_blocked(next)) continue;
            const bool diagonal = offsets[i][0] != 0 && offsets[i][1] != 0;
            if (diagonal && options.prevent_corner_cutting) {
                if (is_blocked({current.cell.x + offsets[i][0], current.cell.z}) ||
                    is_blocked({current.cell.x, current.cell.z + offsets[i][1]})) continue;
            }
            const auto next_index = index(next);
            if (closed[next_index]) continue;
            const float distance = diagonal ? options.diagonal_cost : 1.0F;
            const float candidate = costs[current_index] + distance * traversal_costs_[next_index];
            if (candidate >= costs[next_index]) continue;
            costs[next_index] = candidate;
            parents[next_index] = current_index;
            const float estimate = heuristic(next, goal, options.allow_diagonal, options.diagonal_cost);
            open.push({candidate + estimate, candidate, next});
        }
    }
    return {};
}

} // namespace horror
