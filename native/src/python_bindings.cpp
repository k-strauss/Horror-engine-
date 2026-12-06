#include "horror/navigation_grid.hpp"

#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

namespace py = pybind11;

PYBIND11_MODULE(_horror_native, module) {
    module.doc() = "Optional native acceleration for HORROR ENGINE";
    module.def(
        "find_path",
        [](int width, int depth, const std::vector<std::pair<int, int>>& blocked,
           const std::vector<std::tuple<int, int, float>>& costs,
           std::pair<int, int> start, std::pair<int, int> goal,
           bool allow_diagonal, bool prevent_corner_cutting, float diagonal_cost) {
            horror::NavigationGrid grid(width, depth);
            for (const auto& cell : blocked) grid.set_blocked({cell.first, cell.second});
            for (const auto& cell : costs) {
                grid.set_cost({std::get<0>(cell), std::get<1>(cell)}, std::get<2>(cell));
            }
            const auto path = grid.find_path(
                {start.first, start.second}, {goal.first, goal.second},
                {allow_diagonal, prevent_corner_cutting, diagonal_cost});
            std::vector<std::pair<int, int>> result;
            result.reserve(path.size());
            for (const auto& cell : path) result.emplace_back(cell.x, cell.z);
            return result;
        },
        py::arg("width"), py::arg("depth"), py::arg("blocked"), py::arg("costs"),
        py::arg("start"), py::arg("goal"),
        py::arg("allow_diagonal") = true,
        py::arg("prevent_corner_cutting") = true,
        py::arg("diagonal_cost") = 1.41421356237F);
}
