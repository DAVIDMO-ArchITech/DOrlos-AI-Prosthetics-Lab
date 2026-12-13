using System.Globalization;
using System.Text.Json;
using System.Windows;
using System.Windows.Media;

namespace AIProstheticsLab;

public sealed record CamObject(string Label, double X, double Y, double R, double Dist, string State);

/// <summary>One picture of the hand from the engine: line values, 3D points, camera view.</summary>
public sealed class Frame
{
    public double T;
    public double[] Power = new double[5];
    public int[] S = new int[5];
    public double?[]? F;
    public double I;
    public bool E;
    public bool Real;
    public bool[]? Touch;
    public double[]? Force;      // simulator only: true force on each finger
    public double[][]? Hand3D, Demo3D;
    public double[][] Cam = [];
    public List<CamObject> Objects = new();
    public string Source = "live";
    public string? ObjShape, ObjState;
    public double ObjRadius;
    public double[]? ObjCenter;
    public double?[]? Percent;

    static double[][] Points(JsonElement a) => a.EnumerateArray().Select(p => p.EnumerateArray().Select(v => v.GetDouble()).ToArray()).ToArray();

    public static Frame Parse(JsonElement e)
    {
        var f = new Frame { T = e.GetProperty("t").GetDouble() };
        if (e.TryGetProperty("power", out var pw)) f.Power = pw.EnumerateArray().Select(v => v.GetDouble()).ToArray();
        var lines = e.GetProperty("lines");
        f.S = lines.GetProperty("S").EnumerateArray().Select(v => v.GetInt32()).ToArray();
        if (lines.TryGetProperty("F", out var fv) && fv.ValueKind == JsonValueKind.Array)
            f.F = fv.EnumerateArray().Select(v => v.ValueKind == JsonValueKind.Number ? v.GetDouble() : (double?)null).ToArray();
        f.I = lines.GetProperty("I").GetDouble();
        f.E = lines.GetProperty("E").GetBoolean();
        f.Real = e.TryGetProperty("real", out var r) && r.ValueKind == JsonValueKind.True;
        if (e.TryGetProperty("touch", out var t)) f.Touch = t.EnumerateArray().Select(v => v.GetBoolean()).ToArray();
        if (e.TryGetProperty("force", out var fo)) f.Force = fo.EnumerateArray().Select(v => v.GetDouble()).ToArray();
        if (e.TryGetProperty("hand3d", out var h)) f.Hand3D = Points(h);
        if (e.TryGetProperty("demo3d", out var d)) f.Demo3D = Points(d);
        if (e.TryGetProperty("camera", out var cam))
        {
            f.Cam = Points(cam.GetProperty("hand"));
            f.Source = cam.TryGetProperty("source", out var src) ? src.GetString() ?? "live" : "live";
            foreach (var o in cam.GetProperty("objects").EnumerateArray())
                f.Objects.Add(new CamObject(o.GetProperty("label").GetString() ?? "", o.GetProperty("x").GetDouble(), o.GetProperty("y").GetDouble(),
                    o.GetProperty("r").GetDouble(), o.GetProperty("dist").GetDouble(), o.GetProperty("state").GetString() ?? ""));
        }
        if (e.TryGetProperty("object", out var ob))
        {
            f.ObjShape = ob.GetProperty("shape").GetString();
            f.ObjState = ob.GetProperty("state").GetString();
            f.ObjRadius = ob.GetProperty("radius").GetDouble();
            f.ObjCenter = ob.GetProperty("center").EnumerateArray().Select(v => v.GetDouble()).ToArray();
        }
        if (e.TryGetProperty("percent", out var pc))
            f.Percent = pc.EnumerateArray().Select(v => v.ValueKind == JsonValueKind.Number ? v.GetDouble() : (double?)null).ToArray();
        return f;
    }
}

static class Draw
{
    public static readonly int[][] Bones =
    [
        [0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [5, 9, 10, 11, 12], [9, 13, 14, 15, 16], [13, 17, 18, 19, 20], [0, 17]
    ];
    public static readonly string[] Fingers = ["thumb", "index", "middle", "ring", "pinky"];
    public static Brush B(string hex) { var b = (Brush)new BrushConverter().ConvertFromString(hex)!; b.Freeze(); return b; }
    public static Pen P(Brush b, double w) { var p = new Pen(b, w) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round }; p.Freeze(); return p; }
    public static FormattedText Text(string s, double size, Brush b, bool bold = false) =>
        new(s, CultureInfo.CurrentUICulture, FlowDirection.LeftToRight, new Typeface(new FontFamily("Segoe UI"), FontStyles.Normal, bold ? FontWeights.SemiBold : FontWeights.Normal, FontStretches.Normal), size, b, 1.25);
    public static readonly Brush Teal = B("#19C2D1"), Brand = B("#097D74"), Amber = B("#F1A657"), Green = B("#27B89C"), Red = B("#E5484D"),
        Grey = B("#8A8F98"), Faint = B("#33FFFFFF"), Ink = B("#E6E8EB"), Dim = B("#9AA0A6"), Panel = B("#14181D");
}

/// <summary>The hand in 3D (a fixed view a little from the thumb side), the object, and the person's hand in the demo video.</summary>
public sealed class HandView : FrameworkElement
{
    public HandView() { ClipToBounds = true; }
    Frame? frame;
    public void Show(Frame f) { frame = f; InvalidateVisual(); }

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth, h = ActualHeight;
        dc.DrawRoundedRectangle(Draw.Panel, null, new Rect(0, 0, w, h), 8, 8);
        if (frame?.Hand3D == null)
        {
            var t = Draw.Text(frame?.Real == true ? "Real hand: see the camera view and the lines" : "Waiting for the engine…", 13, Draw.Dim);
            dc.DrawText(t, new Point((w - t.Width) / 2, h / 2 - 8));
            return;
        }
        bool demo = frame.Demo3D != null;
        double scale = Math.Min(w / (demo ? 0.42 : 0.26), h / 0.26);
        var robotCenter = new Point(demo ? w * 0.68 : w * 0.5, h * 0.86);
        // Same viewing angle as the simulated camera (engine/sim.py Camera: yaw 28°, pitch -18°, from the palm side),
        // so this view and the camera view always show the hand the same way round.
        double yaw = 28 * Math.PI / 180, pitch = -18 * Math.PI / 180;
        double cy = Math.Cos(yaw), sy = Math.Sin(yaw), cp = Math.Cos(pitch), sp = Math.Sin(pitch);
        (Point pt, double depth) Proj(double[] p, Point c)
        {
            double x = cy * p[0] + sy * p[2];
            double y = sp * sy * p[0] + cp * p[1] - sp * cy * p[2];
            double d = -cp * sy * p[0] + sp * p[1] + cp * cy * p[2];     // larger is nearer the camera
            return (new Point(c.X + x * scale, c.Y - y * scale), d);
        }
        var items = new List<(double depth, Action draw)>();
        if (demo)
        {
            var c2 = new Point(w * 0.25, h * 0.86);
            var lab = Draw.Text("person's hand (demo video)", 12, Draw.Dim);
            dc.DrawText(lab, new Point(c2.X - lab.Width / 2, 10));
            var ghost = new List<(double, Action)>();
            AddHand(ghost, dc, frame.Demo3D!, p => Proj(p, c2), Draw.B("#C99A7A"), Draw.B("#A87656"), null, scale);
            foreach (var (_, draw) in ghost.OrderBy(i => i.Item1)) draw();
        }
        if (frame.ObjCenter != null && frame.ObjShape != null)
        {
            var color = frame.ObjState switch { "cracked" => Draw.Red, "dropped" => Draw.Grey, "lifting" or "held" => Draw.Green, _ => Draw.Amber };
            var (c, d) = Proj(frame.ObjCenter, robotCenter);
            if (frame.ObjShape == "sphere")
                items.Add((d, () => dc.DrawEllipse(color, Draw.P(Draw.B("#55000000"), 1.5), c, frame.ObjRadius * scale, frame.ObjRadius * scale * 1.15)));
            else
            {
                var a = Proj([frame.ObjCenter[0] - 0.075, frame.ObjCenter[1], frame.ObjCenter[2]], robotCenter).pt;
                var b = Proj([frame.ObjCenter[0] + 0.075, frame.ObjCenter[1], frame.ObjCenter[2]], robotCenter).pt;
                items.Add((d, () => dc.DrawLine(Draw.P(color, frame.ObjRadius * 2 * scale), a, b)));
            }
        }
        AddHand(items, dc, frame.Hand3D, p => Proj(p, robotCenter), Draw.B("#B8C4CC"), Draw.B("#5B6670"), frame, scale);
        foreach (var (_, draw) in items.OrderBy(i => i.depth)) draw();      // far to near
        var title = Draw.Text(frame.Real ? "real hand" : "simulated hand · seen from the camera", 12, Draw.Dim);
        dc.DrawText(title, new Point(robotCenter.X - title.Width / 2, 10));
        if (frame.ObjState is { } st)
        {
            var s = Draw.Text("object: " + st, 12, st == "cracked" ? Draw.Red : st == "dropped" ? Draw.Grey : Draw.Ink, true);
            dc.DrawText(s, new Point(12, h - 24));
        }
    }

    static void AddHand(List<(double, Action)> items, DrawingContext dc, double[][] pts, Func<double[], (Point pt, double depth)> proj,
                        Brush skin, Brush joint, Frame? f, double scale)
    {
        var pp = pts.Select(proj).ToArray();
        int[] idx = [0, 1, 5, 9, 13, 17];
        var palm = new StreamGeometry();
        using (var g = palm.Open())
        {
            g.BeginFigure(pp[idx[0]].pt, true, true);
            foreach (var k in idx.Skip(1)) g.LineTo(pp[k].pt, true, true);
        }
        palm.Freeze();
        double width = 0.016 * scale;
        items.Add((idx.Average(k => pp[k].depth) - 1e-4, () => dc.DrawGeometry(skin, Draw.P(skin, width), palm)));
        for (int b = 0; b < Draw.Bones.Length; b++)
        {
            var chain = Draw.Bones[b];
            bool touching = f?.Touch != null && b < 5 && f.Touch[b];
            var pen = Draw.P(touching ? Draw.Teal : skin, b == 0 ? width * 1.1 : width);
            for (int k = 0; k + 1 < chain.Length; k++)
            {
                var (p0, d0) = pp[chain[k]];
                var (p1, d1) = pp[chain[k + 1]];
                bool tip = b < 5 && k + 2 == chain.Length;
                double glow = 0;
                if (tip && f?.Force != null && f.Touch != null && f.Touch[b]) glow = f.Force[b];
                items.Add(((d0 + d1) / 2, () =>
                {
                    dc.DrawLine(pen, p0, p1);
                    dc.DrawEllipse(joint, null, p1, width * 0.28, width * 0.28);
                    if (glow > 0.05) dc.DrawEllipse(Draw.B("#5519C2D1"), null, p1, width * (0.6 + Math.Min(2, glow)), width * (0.6 + Math.Min(2, glow)));
                }));
            }
        }
    }
}

/// <summary>What the camera reports: 21 hand points in image pixels plus object boxes.</summary>
public sealed class CameraView : FrameworkElement
{
    public CameraView() { ClipToBounds = true; }
    Frame? frame;
    public void Show(Frame f) { frame = f; InvalidateVisual(); }

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth, h = ActualHeight;
        dc.DrawRoundedRectangle(Draw.B("#0B0E12"), null, new Rect(0, 0, w, h), 8, 8);
        double k = Math.Min(w / 640, h / 480);
        double ox = (w - 640 * k) / 2, oy = (h - 480 * k) / 2;
        Point P(double x, double y) => new(ox + x * k, oy + y * k);
        for (int gx = 0; gx <= 640; gx += 80) dc.DrawLine(Draw.P(Draw.B("#14FFFFFF"), 1), P(gx, 0), P(gx, 480));
        for (int gy = 0; gy <= 480; gy += 80) dc.DrawLine(Draw.P(Draw.B("#14FFFFFF"), 1), P(0, gy), P(640, gy));
        if (frame == null) return;
        foreach (var o in frame.Objects)
        {
            dc.DrawEllipse(null, Draw.P(Draw.Amber, 2), P(o.X, o.Y), o.R * k, o.R * k);
            dc.DrawText(Draw.Text($"{o.Label}  {o.Dist * 100:0} cm", 11, Draw.Amber), P(o.X + o.R + 4, o.Y - 8));
        }
        var c = frame.Cam;
        bool any = c.Length == 21 && c.Any(p => p[0] != 0 || p[1] != 0);
        if (any)
        {
            var color = frame.Source == "video" ? Draw.B("#E8B48C") : Draw.Teal;
            var pen = Draw.P(color, 2);
            foreach (var chain in Draw.Bones)
                for (int i = 0; i + 1 < chain.Length; i++) dc.DrawLine(pen, P(c[chain[i]][0], c[chain[i]][1]), P(c[chain[i + 1]][0], c[chain[i + 1]][1]));
            foreach (var p in c) dc.DrawEllipse(Draw.Ink, null, P(p[0], p[1]), 2.6, 2.6);
        }
        var badge = frame.Source == "video" ? "DEMO VIDEO" : "LIVE CAMERA";
        var t = Draw.Text(badge + (any ? "  ·  21 hand points" : "  ·  no hand in view"), 11, frame.Source == "video" ? Draw.Amber : Draw.Dim, true);
        dc.DrawText(t, new Point(10, 8));
    }
}

/// <summary>Every labeled line as a live meter: M (motor power), S (position), F (force), I (current), E (stop).</summary>
public sealed class LinesView : FrameworkElement
{
    Frame? frame;
    public string[]? FingerOfSense;   // names from calibration or the AI's map, shown next to S/F lines
    public string[]? FingerOfMotor;
    public void Show(Frame f) { frame = f; InvalidateVisual(); }
    protected override Size MeasureOverride(Size s) => new(Math.Min(s.Width, 420), Math.Min(17 * 19 + 8, double.IsInfinity(s.Height) ? 999 : s.Height));

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth;
        double row = Math.Clamp((ActualHeight - 8) / 17, 12, 19), x0 = 34, bw = Math.Max(60, w - x0 - 120);
        int r = 0;
        void Bar(string name, double v, double lo, double hi, string text, Brush color, bool bipolar = false, string? note = null)
        {
            double y = 4 + r++ * row;
            dc.DrawText(Draw.Text(name, 11, Draw.Dim, true), new Point(0, y));
            var track = new Rect(x0, y + 4, bw, row - 9);
            dc.DrawRoundedRectangle(Draw.B("#22FFFFFF"), null, track, 3, 3);
            double fr = Math.Clamp((v - lo) / (hi - lo), 0, 1);
            if (bipolar)
            {
                double mid = x0 + bw / 2, end = x0 + bw * fr;
                dc.DrawRoundedRectangle(color, null, new Rect(Math.Min(mid, end), y + 4, Math.Abs(end - mid), row - 9), 3, 3);
                dc.DrawLine(Draw.P(Draw.Dim, 1), new Point(mid, y + 2), new Point(mid, y + row - 3));
            }
            else dc.DrawRoundedRectangle(color, null, new Rect(x0, y + 4, bw * fr, row - 9), 3, 3);
            dc.DrawText(Draw.Text(text + (note == null ? "" : "  " + note), 11, Draw.Ink), new Point(x0 + bw + 8, y));
        }
        var f = frame;
        for (int i = 0; i < 5; i++) Bar($"M{i + 1}", f?.Power[i] ?? 0, -1, 1, $"{(f?.Power[i] ?? 0) * 100,4:0}%", Draw.Amber, true, FingerOfMotor?[i]);
        for (int i = 0; i < 5; i++) Bar($"S{i + 1}", f?.S[i] ?? 0, 0, 4095, $"{f?.S[i] ?? 0,4}", Draw.Teal, false, FingerOfSense?[i]);
        for (int i = 0; i < 5; i++)
        {
            var v = f?.F?[i];
            Bar($"F{i + 1}", v ?? 0, 0, 6, v == null ? "no sensor" : $"{v:0.00} N", Draw.B("#9A7BEA"));
        }
        Bar("I", f?.I ?? 0, 0, 2.5, $"{f?.I ?? 0:0.00} A", Draw.B("#D0A146"));
        double ye = 4 + r * row;
        dc.DrawText(Draw.Text("E", 11, Draw.Dim, true), new Point(0, ye));
        bool e = f?.E == true;
        dc.DrawEllipse(e ? Draw.Red : Draw.Green, null, new Point(x0 + 7, ye + row / 2 - 1), 6, 6);
        dc.DrawText(Draw.Text(e ? "EMERGENCY STOP PRESSED" : "emergency stop released", 11, e ? Draw.Red : Draw.Ink, e), new Point(x0 + 20, ye));
    }
}

/// <summary>A small chart: a line of values with optional colored markers.</summary>
public sealed class ChartView : FrameworkElement
{
    public string Title = "", YLabel = "";
    public readonly List<(double x, double y, Brush? mark)> Points = new();
    public void Refresh() => InvalidateVisual();
    protected override Size MeasureOverride(Size s) => new(Math.Min(s.Width, 500), 170);

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth, h = ActualHeight;
        dc.DrawText(Draw.Text(Title, 12, Draw.Ink, true), new Point(0, 0));
        var area = new Rect(36, 24, Math.Max(10, w - 46), Math.Max(10, h - 46));
        dc.DrawLine(Draw.P(Draw.B("#44FFFFFF"), 1), area.BottomLeft, area.BottomRight);
        dc.DrawLine(Draw.P(Draw.B("#44FFFFFF"), 1), area.BottomLeft, area.TopLeft);
        if (Points.Count == 0)
        {
            dc.DrawText(Draw.Text("no data yet", 11, Draw.Dim), new Point(area.Left + 10, area.Top + area.Height / 2 - 8));
            return;
        }
        double xmax = Math.Max(1, Points.Max(p => p.x)), ymax = Math.Max(1e-6, Points.Max(p => p.y)) * 1.1;
        dc.DrawText(Draw.Text($"{ymax:0.#}", 10, Draw.Dim), new Point(0, area.Top - 6));
        dc.DrawText(Draw.Text("0", 10, Draw.Dim), new Point(20, area.Bottom - 8));
        dc.DrawText(Draw.Text(YLabel, 10, Draw.Dim), new Point(area.Left + 4, area.Top - 2));
        Point P((double x, double y, Brush? m) p) => new(area.Left + area.Width * (Points.Count == 1 ? 0.5 : (p.x - 1) / Math.Max(1, xmax - 1)), area.Bottom - area.Height * p.y / ymax);
        var pen = Draw.P(Draw.Teal, 2);
        for (int i = 0; i + 1 < Points.Count; i++) dc.DrawLine(pen, P(Points[i]), P(Points[i + 1]));
        foreach (var p in Points) dc.DrawEllipse(p.mark ?? Draw.Teal, null, P(p), 4, 4);
        dc.DrawText(Draw.Text($"try {xmax:0}", 10, Draw.Dim), new Point(area.Right - 34, area.Bottom + 4));
    }
}
