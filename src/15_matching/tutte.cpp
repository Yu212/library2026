// Requires mm and mod.
#pragma once
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <random>
#include <utility>
#include <vector>

int matInv(std::vector<std::vector<mm>>& A) {
    int n = A.size(), rank = 0;
    std::vector<std::vector<mm>> B(n, std::vector<mm>(n, 0));
    for (int i = 0; i < n; ++i) B[i][i] = 1;
    for (int j = 0; j < n; ++j) {
        int p = rank;
        while (p < n && A[p][j].x == 0) ++p;
        if (p == n) continue;
        A[rank].swap(A[p]);
        B[rank].swap(B[p]);
        mm s = A[rank][j].inv();
        for (int k = 0; k < n; ++k) {
            A[rank][k] *= s;
            B[rank][k] *= s;
        }
        for (int i = 0; i < n; ++i) {
            if (i == rank || A[i][j].x == 0) continue;
            mm t = A[i][j];
            for (int k = 0; k < n; ++k) {
                A[i][k] -= t * A[rank][k];
                B[i][k] -= t * B[rank][k];
            }
        }
        ++rank;
    }
    if (rank == n) A.swap(B);
    return rank;
}

std::vector<std::pair<int, int>> generalMatching(
        int n, const std::vector<std::pair<int, int>>& edges) {
    using Matrix = std::vector<std::vector<mm>>;
    static std::mt19937 rng(std::random_device{}());
    std::uniform_int_distribution<uint32_t> weight(0, mod - 1);
    Matrix mat(n, std::vector<mm>(n)), inv;
    for (auto [u, v] : edges) {
        mm w = weight(rng);
        mat[u][v] = w;
        mat[v][u] = mm(0) - w;
    }
    int rank = matInv(inv = mat), m = 2 * n - rank;
    assert(rank % 2 == 0);
    if (m != n) {
        mat.resize(m);
        for (auto& row : mat) row.resize(m);
        do {
            for (int i = 0; i < n; ++i) {
                for (int j = n; j < m; ++j) {
                    mm w = weight(rng);
                    mat[i][j] = w;
                    mat[j][i] = mm(0) - w;
                }
            }
        } while (matInv(inv = mat) != m);
    }
    std::vector<bool> active(m, true);
    std::vector<std::pair<int, int>> result;
    for (int step = 0; step < m / 2; ++step) {
        int u = -1, v = -1;
        for (int i = 0; i < m && u < 0; ++i) {
            if (!active[i]) continue;
            for (int j = i + 1; j < m; ++j) {
                if (active[j] && inv[i][j].x && mat[i][j].x) {
                    u = i;
                    v = j;
                    break;
                }
            }
        }
        assert(u >= 0);
        if (v < n) result.emplace_back(u, v);
        active[u] = active[v] = false;
        for (int pass = 0; pass < 2; ++pass) {
            mm pivot = inv[u][v].inv();
            for (int i = 0; i < m; ++i) {
                if (!active[i] || !inv[i][v].x) continue;
                mm factor = inv[i][v] * pivot;
                for (int j = 0; j < m; ++j) {
                    if (active[j]) inv[i][j] -= factor * inv[u][j];
                }
            }
            std::swap(u, v);
        }
    }
    return result;
}
