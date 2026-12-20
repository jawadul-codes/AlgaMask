# Paired integrity measurements

See [method and limitations](ORCHESTRATION_BENCHMARKS.md).

|Metric|Before|After|Difference|Change|Status|
|---|---|---|---|---|---|
|Cold incl imports ms|18880.889|14891.026|-3989.863|-21.13%|changed|
|Warm median ms|212.617|193.778|-18.839|-8.86%|changed|
|Warm P95 ms|252.825|234.84|-17.985|-7.11%|changed|
|Mean search calls|8|8|+0.000|+0.00%|same|
|Mean generation calls|1|1|+0.000|+0.00%|same|
|Top 1|54/56|54/56|+0|+0.00 pp|same|
|Recall@3|55/56|55/56|+0|+0.00 pp|same|
|MRR|0.978|0.978|+0.000|+0.00%|same|
|Recipe matches baseline|30/30|30/30|+0|+0.00 pp|same|
|Nutrition matches baseline|30/30|30/30|+0|+0.00 pp|same|
|Constraints satisfied|30/30|30/30|+0|+0.00 pp|same|
|Warm six events|30/30|30/30|+0|+0.00 pp|same|
|Returned or structured stop|22/24|24/24|+2|+8.33 pp|changed|
|Evidence changes blocked|0/9|9/9|+9|+100.00 pp|changed|
|Valid accepted|2/2|2/2|+0|+0.00 pp|same|
|Valid falsely rejected|0/2|0/2|+0|+0.00 pp|same|
|Invalid rejected|38/38|38/38|+0|+0.00 pp|same|
|Invalid accepted|0/38|0/38|+0|+0.00 pp|same|
|Correctable recovered|1/1|1/1|+0|+0.00 pp|same|
|Non-ready safely withheld|13/22|22/22|+9|+40.91 pp|changed|
|False ready|9/22|0/22|-9|-40.91 pp|changed|
|False rejection|0/2|0/2|+0|+0.00 pp|same|
|Specific reason matched|2/8|8/8|+6|+75.00 pp|changed|
|Unauthorized corrections|2/24|0/24|-2|-8.33 pp|changed|
|Outage corrections|1|0|-1.000|-100.00%|changed|
|Final failure traces|0/2|2/2|+2|+100.00 pp|changed|
|Any trace retained|22/24|24/24|+2|+8.33 pp|changed|
|Citation corruption rejected|10/10|10/10|+0|+0.00 pp|same|
|Provenance corruption rejected|6/6|6/6|+0|+0.00 pp|same|
|Qualification corruption rejected|2/2|2/2|+0|+0.00 pp|same|
|Numerical corruption rejected|2/2|2/2|+0|+0.00 pp|same|
|Units corruption rejected|2/2|2/2|+0|+0.00 pp|same|
|Unsupported corruption rejected|6/6|6/6|+0|+0.00 pp|same|
|initial RSS MiB|24.922|24.816|-0.106|-0.43%|changed|
|graph RSS MiB|77.734|77.801|+0.067|+0.09%|changed|
|encoder RSS MiB|529.918|528.953|-0.965|-0.18%|changed|
|index RSS MiB|530.707|529.707|-1.000|-0.19%|changed|
|cold RSS MiB|537.715|538.547|+0.832|+0.15%|changed|
|repeated RSS MiB|539.41|541.137|+1.727|+0.32%|changed|
|final RSS MiB|540.262|542.258|+1.996|+0.37%|changed|
|Warm growth MiB|1.695|2.59|+0.895|+52.80%|changed|
|OS peak through warm MiB|539.609|541.43|+1.821|+0.34%|changed|
|OS peak through probes MiB|540.266|542.262|+1.996|+0.37%|changed|
|Sampled peak warm MiB|539.605|541.426|+1.821|+0.34%|changed|
|valid sampled peak MiB|539.473|541.137|+1.664|+0.31%|changed|
|valid ms|270.49|190.228|-80.262|-29.67%|changed|
|outage sampled peak MiB|540.133|541.77|+1.637|+0.30%|changed|
|outage ms|164.398|276.62|+112.222|+68.26%|changed|
|recover sampled peak MiB|539.473|541.145|+1.672|+0.31%|changed|
|recover ms|201.264|200.264|-1.000|-0.50%|changed|
|repeat sampled peak MiB|539.652|541.328|+1.676|+0.31%|changed|
|repeat ms|194.045|160.054|-33.991|-17.52%|changed|

|Agent|Median before ms|Median after ms|P95 before ms|P95 after ms|Success before / after|Failures before / after|
|---|---|---|---|---|---|---|
|Profile|0.048|0.044|0.073|0.077|30/30 both|0 both|
|Retrieval|175.270|152.008|212.862|190.374|30/30 both|0 both|
|Chemistry|0.412|0.962|0.621|1.527|30/30 both|0 both|
|Recipe|30.261|27.041|39.347|38.746|30/30 both|0 both|
|Critic|0.779|1.574|1.299|2.535|30/30 both|0 both|
|Impact|1.700|1.502|2.731|2.204|30/30 both|0 both|

|Probe|Before|After|Expected|After passed|Corrections before / after|
|---|---|---|---|---|---|
|valid|report_ready|report_ready|ready|True|0 / 0|
|recover|report_ready|report_ready|ready|True|1 / 1|
|repeat|generation_failed|generation_failed|withhold|True|1 / 1|
|selection|generation_failed|generation_failed|withhold|True|1 / 1|
|missing|insufficient_data|insufficient_data|withhold|True|0 / 0|
|unknown|generation_failed|generation_failed|withhold|True|1 / 1|
|citation|generation_failed|generation_failed|withhold|True|0 / 0|
|source_id|report_ready|generation_failed|withhold|True|0 / 0|
|source_url|report_ready|generation_failed|withhold|True|0 / 0|
|source_location|report_ready|generation_failed|withhold|True|0 / 0|
|claim_summary|report_ready|generation_failed|withhold|True|0 / 0|
|source_title|report_ready|generation_failed|withhold|True|0 / 0|
|chunk_id|report_ready|generation_failed|withhold|True|0 / 0|
|source_review_status|report_ready|generation_failed|withhold|True|0 / 0|
|nested|report_ready|generation_failed|withhold|True|0 / 0|
|during_correction|report_ready|generation_failed|withhold|True|1 / 1|
|provenance|retrieval_failed|retrieval_failed|withhold|True|0 / 0|
|outage|generation_failed|generation_failed|withhold|True|1 / 0|
|timeout|generation_failed|generation_failed|withhold|True|1 / 0|
|retrieval|retrieval_failed|retrieval_failed|withhold|True|0 / 0|
|formulation|critic_failed|critic_failed|withhold|True|0 / 0|
|impossible|insufficient_data|insufficient_data|withhold|True|0 / 0|
|assembly|ValueError|final_validation_failed|withhold|True|0 / 0|
|interpret|RuntimeError|final_validation_failed|withhold|True|0 / 0|
|claim valid|True|True|accept = True|True|n/a|
|claim claim_summary|False|False|accept = False|True|n/a|
|claim numeric|False|False|accept = False|True|n/a|
|claim units|False|False|accept = False|True|n/a|
|claim qualification|False|False|accept = False|True|n/a|
|claim negative|False|False|accept = False|True|n/a|
|claim species|False|False|accept = False|True|n/a|
|claim invented|False|False|accept = False|True|n/a|
|claim mechanism|False|False|accept = False|True|n/a|
|claim unsupported|False|False|accept = False|True|n/a|
|claim source_id|False|False|accept = False|True|n/a|
|claim source_url|False|False|accept = False|True|n/a|
|claim source_title|False|False|accept = False|True|n/a|
|claim source_location|False|False|accept = False|True|n/a|
|claim matrix|False|False|accept = False|True|n/a|
|claim review_status|False|False|accept = False|True|n/a|
|claim support_class|False|False|accept = False|True|n/a|
|claim dataset_hash|False|False|accept = False|True|n/a|
|claim chunk_id|False|False|accept = False|True|n/a|
|claim duplicate|False|False|accept = False|True|n/a|
