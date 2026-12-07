#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

extern "C" {

struct SafetyInputC {
    double reserve_usd;
    double volume_24h_usd;
    double buys_24h;
    double sells_24h;
    double top10_holder_pct;
    double trade_usd;
    int32_t mintable;
    int32_t freezable;
};

struct SafetyVerdictC {
    int32_t safety_score;    // 0..100
    int32_t verdict_code;    // 0=SAFE, 1=CAUTION, 2=RISKY
    double exit_cost_pct;
    double sell_pressure_pct;
    int32_t whale_risk;
};

EXPORT double score_consumer_safety(
    const SafetyInputC* inputs,
    SafetyVerdictC* outputs,
    int32_t count
) {
    auto t0 = std::chrono::high_resolution_clock::now();
    for (int32_t i = 0; i < count; ++i) {
        double reserve = std::max(0.0, inputs[i].reserve_usd);
        double trade = std::max(1.0, inputs[i].trade_usd);
        double buys = std::max(0.0, inputs[i].buys_24h);
        double sells = std::max(0.0, inputs[i].sells_24h);
        double top10 = std::max(0.0, std::min(100.0, inputs[i].top10_holder_pct));

        double half_depth = std::max(1.0, reserve * 0.5);
        double slip_pct = (trade / (half_depth + trade)) * 100.0;
        double exit_cost = std::round(std::min(99.0, slip_pct * 2.0) * 100.0) / 100.0;
        double sell_pct = (buys + sells > 0.0) ? (sells / (buys + sells)) * 100.0 : 50.0;

        int32_t score = 100;
        if (reserve < 10000.0) score -= 45;
        else if (reserve < 50000.0) score -= 18;

        if (exit_cost > 5.0) score -= 30;
        else if (exit_cost > 1.5) score -= 10;

        int32_t whale = (top10 > 50.0) ? 1 : 0;
        if (top10 > 65.0) score -= 25;
        else if (top10 > 45.0) score -= 10;

        if (inputs[i].mintable != 0) score -= 20;
        if (inputs[i].freezable != 0) score -= 15;
        if (sell_pct > 70.0) score -= 10;

        score = std::max(0, std::min(100, score));

        int32_t verdict = 0; // SAFE
        if (score < 50 || reserve < 5000.0) {
            verdict = 2; // RISKY
        } else if (score < 75 || inputs[i].mintable != 0 || whale == 1) {
            verdict = 1; // CAUTION
        }

        outputs[i].safety_score = score;
        outputs[i].verdict_code = verdict;
        outputs[i].exit_cost_pct = exit_cost;
        outputs[i].sell_pressure_pct = std::round(sell_pct * 10.0) / 10.0;
        outputs[i].whale_risk = whale;
    }
    auto t1 = std::chrono::high_resolution_clock::now();
    return std::chrono::duration<double, std::micro>(t1 - t0).count();
}

}
