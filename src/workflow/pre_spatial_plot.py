"""Optional scientific overview of saved A and weather evidence, without D."""
from pathlib import Path

from src.workflow.pre_spatial_evidence import build_temporal_case_summary
from src.workflow.scientific_case import load_case,utc
from src.workflow.space_weather_evidence import describe_export_cadence,validate_space_weather_report
from src.workflow.window_sensitivity import utc_epoch


def save_pre_spatial_overview(case,temporal,weather,path):
    """Plot original epochs and export bins; no resampling or anomaly calculation."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as dates
    case=load_case(case)
    summary=build_temporal_case_summary(case,temporal)
    if (validate_space_weather_report(weather)!=weather or weather["case_id"]!=case.case_id
            or any(weather["window"][key]!=temporal["analysis"][key] for key in ("start_utc","end_utc"))):
        raise ValueError("Overview requires validated same-case weather")
    path=Path(path)
    if path.exists():
        raise FileExistsError("Scientific overview requires a fresh output")
    rows=temporal.get("observations",temporal.get("hourly",[]))
    epochs=[utc(r["timestamp_utc"]) for r in rows]
    fig,axes=plt.subplots(5,1,figsize=(13,11),sharex=True,constrained_layout=True)
    for key,color,label in (("observed","black","Original TEC epochs"),("median","#e69f00","Reference median"),
                            ("upper_bound","#888888","Quartile bounds"),("lower_bound","#888888",None)):
        axes[0].plot(epochs,[r[key] for r in rows],color=color,lw=.9,label=label)
    for polarity,color,label in ((1,"#d55e00","Positive"),(-1,"#0072b2","Negative")):
        selected=[r for r in rows if r["anomaly_code"]==polarity]
        axes[0].scatter([utc(r["timestamp_utc"]) for r in selected],[r["observed"] for r in selected],
                        c=color,s=12,label=label,zorder=3)
    axes[0].set_ylabel("TEC (TECU)")
    axes[0].set_title(f"{case.case_id}: native A, k={temporal['parameters']['threshold_multiplier']}, "
                     f"{temporal['parameters']['reference_days']}-day reference\n"
                     f"TEC at nearest GIM center ({temporal['location']['grid_latitude']}, {temporal['location']['grid_longitude']})")
    axes[0].legend(ncol=4,fontsize=8,loc="upper left")
    daily=summary["daily_observations"]
    days=[utc(d["date_utc"]+"T12:00:00Z") for d in daily]
    axes[1].bar(days,[d["positive"] for d in daily],width=.85,color="#d55e00",label="Positive")
    axes[1].bar(days,[d["negative"] for d in daily],bottom=[d["positive"] for d in daily],width=.85,color="#0072b2",label="Negative")
    axes[1].bar(days,[d["valid_normal"] for d in daily],bottom=[d["positive"]+d["negative"] for d in daily],
                width=.85,color="#cccccc",label="Normal")
    axes[1].set_ylabel("Native\nobservations/day")
    axes[1].legend(ncol=3,fontsize=8,loc="upper left")
    diagnostics=describe_export_cadence(weather)
    for ax,key,label,color in zip(axes[2:],("kp","dst","f107"),("Kp (3 h export bins)","Dst (nT; 1 h)","F10.7 (sfu; daily export bins)"),
                                  ("#009e73","#0072b2","#cc79a7")):
        cadence=weather["resolution"][key]["native_resolution_hours"]
        seen=set()
        points=[]
        for row in weather["rows"]:
            value=row["values"][key]
            if value is None:
                continue
            group=utc_epoch(row["timestamp_utc"])//(cadence*3600)
            if diagnostics[key]["intervals_with_multiple_values"] or group not in seen:
                points.append((utc(row["timestamp_utc"]),value))
                seen.add(group)
        ax.plot([p[0] for p in points],[p[1] for p in points],"o-",ms=2.5,lw=.7,color=color)
        ax.set_ylabel(label,fontsize=9)
    for ax in axes:
        ax.grid(alpha=.2)
    locator=dates.AutoDateLocator(minticks=6,maxticks=11)
    axes[-1].xaxis.set_major_locator(locator)
    axes[-1].xaxis.set_major_formatter(dates.ConciseDateFormatter(locator))
    axes[-1].set_xlabel("UTC. Weather markers label exported native bins; repeated rows are not new independent measurements.")
    fig.suptitle("Descriptive pre-spatial evidence; no earthquake attribution or spatial verification",fontsize=12)
    path.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(path,dpi=180)
    plt.close(fig)
    return path
