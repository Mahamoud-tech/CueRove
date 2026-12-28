using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("CueRove")]
[assembly: AssemblyProduct("CueRove")]
[assembly: AssemblyDescription("Search and review your recordings")]
[assembly: AssemblyFileVersion("0.2.0.3")]

internal static class CueRoveLauncher {
    private static string Run(string root, bool noBrowser) {
        string url=CueRoveRuntime.Start(root);
        if(url!=null && !noBrowser)Process.Start(new ProcessStartInfo(url){UseShellExecute=true});
        return url;
    }
    [STAThread]
    private static int Main(string[] args) {
        string root=AppDomain.CurrentDomain.BaseDirectory;bool quiet=Array.IndexOf(args,"--quiet")>=0;bool noBrowser=Array.IndexOf(args,"--no-browser")>=0;
        if(quiet){try{Run(root,noBrowser);return 0;}catch(Exception error){File.WriteAllText(Path.Combine(root,"launch-error.txt"),error.Message);return 1;}}
        Application.EnableVisualStyles();
        using(Form form=new Form()) {
            form.Text="CueRove";form.ClientSize=new Size(360,115);form.StartPosition=FormStartPosition.CenterScreen;form.FormBorderStyle=FormBorderStyle.FixedDialog;form.MaximizeBox=false;form.MinimizeBox=false;
            string icon=Path.Combine(root,"assets","cuerove.ico");if(File.Exists(icon))form.Icon=new Icon(icon);
            PictureBox mark=new PictureBox(){Left=20,Top=26,Width=56,Height=56,SizeMode=PictureBoxSizeMode.Zoom};string png=Path.Combine(root,"assets","cuerove.png");if(File.Exists(png))mark.Image=Image.FromFile(png);form.Controls.Add(mark);
            form.Controls.Add(new Label(){Left=94,Top=25,Width=245,Height=30,Text="CueRove",Font=new Font("Segoe UI",16,FontStyle.Bold)});
            Label status=new Label(){Left=96,Top=63,Width=245,Height=30,Text="Opening your workspaceâ€¦",Font=new Font("Segoe UI",10)};form.Controls.Add(status);
            form.Shown+=async (sender,eventArgs)=>{try{await Task.Run(()=>Run(root,noBrowser));form.Close();}catch(Exception error){MessageBox.Show(form,error.Message,"CueRove",MessageBoxButtons.OK,MessageBoxIcon.Error);form.Close();}};
            Application.Run(form);if(mark.Image!=null)mark.Image.Dispose();
        }
        return 0;
    }
}
