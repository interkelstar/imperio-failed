// One WPF window. The only extra automation metadata is a real controller link.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Runtime.Versioning;
using System.Threading;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Automation.Peers;
using System.Windows.Controls;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Threading;

[assembly: TargetFramework(".NETFramework,Version=v4.8")]

sealed class Disclosure : Button
{
    public ListBox Controlled;

    protected override AutomationPeer OnCreateAutomationPeer()
    {
        return new DisclosurePeer(this);
    }

    sealed class DisclosurePeer : ButtonAutomationPeer
    {
        readonly Disclosure button;

        public DisclosurePeer(Disclosure owner) : base(owner) { button = owner; }

        protected override List<AutomationPeer> GetControlledPeersCore()
        {
            return new List<AutomationPeer> {
                UIElementAutomationPeer.CreatePeerForElement(button.Controlled)
            };
        }
    }
}

// Draw a noninteractive label directly, without a nested Text control.
// The control's Name and the painted string both come from the same label.
sealed class Caption : FrameworkElement
{
    readonly string text;

    public Caption(string value)
    {
        text = value;
        Height = 28;
        Width = 260;
        IsHitTestVisible = false;
    }

    protected override void OnRender(DrawingContext dc)
    {
        base.OnRender(dc);
        FormattedText label = new FormattedText(text, CultureInfo.InvariantCulture,
            FlowDirection.LeftToRight, new Typeface("Segoe UI"), 16, Brushes.Black,
            VisualTreeHelper.GetDpi(this).PixelsPerDip);
        dc.DrawText(label, new Point(4, 2));
    }
}

sealed class PanelWindow : Window
{
    readonly string token;
    readonly Canvas holder = new Canvas { ClipToBounds = true, Background = Brushes.White };
    readonly ListBox listing = new ListBox {
        Width = 342, Height = 144, SelectionMode = SelectionMode.Single
    };
    readonly Button disclosure;
    readonly DispatcherTimer timeout = new DispatcherTimer();
    int invocations, selections;

    public PanelWindow(string id, bool connected)
    {
        token = id;
        Title = "Imperio list " + token;
        Width = 420;
        Height = 284;
        WindowStyle = WindowStyle.None;
        ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.CenterScreen;
        Content = holder;
        disclosure = connected ? new Disclosure { Controlled = listing } : new Button();
        disclosure.Height = 48;
        disclosure.Width = listing.Width;
        Label(disclosure, "Show samples", "samples");
        Canvas.SetLeft(disclosure, 38);
        Canvas.SetTop(disclosure, 24);
        holder.Children.Add(disclosure);

        // Every item is realized, even when clipped. The fixed panel needs
        // no scrollbar, scroll host, item virtualization or editable fields.
        listing.Template = new ControlTemplate(typeof(ListBox)) {
            VisualTree = new FrameworkElementFactory(typeof(ItemsPresenter))
        };
        listing.ItemsPanel = new ItemsPanelTemplate(new FrameworkElementFactory(typeof(StackPanel)));
        VirtualizingPanel.SetIsVirtualizing(listing, false);
        AutomationProperties.SetAutomationId(listing, "options");
        AutomationProperties.SetName(listing, "Paper samples");
        AutomationProperties.SetIsOffscreenBehavior(listing, IsOffscreenBehavior.FromClip);
        foreach (string value in new[] { "Ivory", "Sand", "Indigo" })
        {
            ListBoxItem row = new ListBoxItem { Height = 46, Width = 336 };
            Label(row, value, "paper" + listing.Items.Count);
            AutomationProperties.SetIsOffscreenBehavior(row, IsOffscreenBehavior.FromClip);
            listing.Items.Add(row);
        }
        listing.SelectedIndex = 0;
        Canvas.SetLeft(listing, 38);
        Canvas.SetTop(listing, Height + 32);
        holder.Children.Add(listing);
        disclosure.Click += delegate {
            invocations++;
            Canvas.SetTop(listing, 98);
            holder.UpdateLayout();
        };
        listing.SelectionChanged += delegate { selections++; };
        ContentRendered += Ready;
        timeout.Interval = TimeSpan.FromSeconds(45);
        timeout.Tick += delegate { Close(); };
        timeout.Start();
    }

    static void Label(ContentControl control, string value, string id)
    {
        control.Content = new Caption(value);
        AutomationProperties.SetName(control, value);
        AutomationProperties.SetAutomationId(control, id);
    }

    void Ready(object sender, EventArgs e)
    {
        ContentRendered -= Ready;
        if (IsActive) disclosure.Focus();
        Dispatcher.BeginInvoke(DispatcherPriority.ApplicationIdle, new Action(Report));
        Thread reader = new Thread(ReadCommands) { IsBackground = true };
        reader.Start();
    }

    void ReadCommands()
    {
        while (true)
        {
            string line = Console.ReadLine();
            if (line != "observe" && line != "disable")
            {
                Dispatcher.BeginInvoke(new Action(Close));
                return;
            }
            Dispatcher.BeginInvoke(DispatcherPriority.Normal, new Action(delegate {
                if (line == "disable") listing.IsEnabled = false;
                Dispatcher.BeginInvoke(DispatcherPriority.ApplicationIdle, new Action(Report));
            }));
        }
    }

    Rect Bounds(FrameworkElement element)
    {
        return element.TransformToAncestor(holder).TransformBounds(new Rect(element.RenderSize));
    }

    bool Hit(FrameworkElement item)
    {
        Rect bounds = Bounds(item);
        Point center = new Point(bounds.Left + bounds.Width/2, bounds.Top + bounds.Height/2);
        DependencyObject hit = holder.InputHitTest(center) as DependencyObject;
        while (hit != null && hit != holder)
        {
            if (hit == item) return true;
            hit = VisualTreeHelper.GetParent(hit);
        }
        return false;
    }

    void Report()
    {
        // Observe actual layout, hit testing, selected index and event counts
        // from the window thread. Never derive any of these facts from UIA.
        Rect client = new Rect(holder.RenderSize);
        Rect region = Bounds(listing);
        bool shown = region.Width > 0 && region.Height > 0 && client.Contains(region);
        bool hidden = region.Width > 0 && region.Height > 0 && !client.IntersectsWith(region);
        int hits = 0;
        foreach (ListBoxItem item in listing.Items)
        {
            Rect bounds = Bounds(item);
            if (bounds.Width <= 0 || bounds.Height <= 0 || !region.Contains(bounds)) shown = hidden = false;
            if (Hit(item)) hits++;
        }
        Console.WriteLine("{0} {1} {2} {3} {4} {5} {6} {7} {8} {9} {10}",
            token, Process.GetCurrentProcess().Id, new WindowInteropHelper(this).Handle.ToInt64(),
            invocations, selections, listing.SelectedIndex, shown ? 1 : hidden ? 0 : -1,
            hits, IsActive ? 1 : 0, Hit(disclosure) ? 1 : 0, listing.IsEnabled ? 1 : 0);
        Console.Out.Flush();
    }

    [STAThread]
    static int Main(string[] args)
    {
        if (args.Length != 2 || args[0].Length != 24 ||
            (args[1] != "linked" && args[1] != "ordinary") || Console.ReadLine() != args[0]) return 2;
        return new Application().Run(new PanelWindow(args[0], args[1] == "linked"));
    }
}
