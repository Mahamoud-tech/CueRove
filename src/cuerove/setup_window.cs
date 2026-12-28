using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Management;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

internal static class CueRoveSetupWindow {
    private static readonly string Root=AppDomain.CurrentDomain.BaseDirectory.TrimEnd(Path.DirectorySeparatorChar);
    private static string IconFile(string root){string asset=Path.Combine(root,"assets","cuerove.ico");return File.Exists(asset)?asset:Path.Combine(root,"CueRove.ico");}
    private static Form Window(string title,int height) {
        Form form=new Form(){Text=title,ClientSize=new Size(620,height),StartPosition=FormStartPosition.CenterScreen,FormBorderStyle=FormBorderStyle.FixedDialog,MaximizeBox=false,Font=new Font("Segoe UI",10)};
        if(File.Exists(IconFile(Root)))form.Icon=new Icon(IconFile(Root));
        return form;
    }
    private static Label Label(Form form,string text,int x,int y,int width,int height){Label label=new Label(){Text=text,Left=x,Top=y,Width=width,Height=height};form.Controls.Add(label);return label;}
    private static string Run(string python,string arguments,string directory) {
        ProcessStartInfo info=new ProcessStartInfo(python,arguments){WorkingDirectory=directory,UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true};
        using(Process process=Process.Start(info)){Task<string> errors=process.StandardError.ReadToEndAsync();string output=process.StandardOutput.ReadToEnd();process.WaitForExit();if(process.ExitCode!=0)throw new InvalidOperationException(errors.Result);return output;}
    }
    private static void CopyTree(string source,string destination) {
        Directory.CreateDirectory(destination);
        foreach(string file in Directory.GetFiles(source))File.Copy(file,Path.Combine(destination,Path.GetFileName(file)),true);
        foreach(string folder in Directory.GetDirectories(source))CopyTree(folder,Path.Combine(destination,Path.GetFileName(folder)));
    }
    private static void Shortcut(string file,string application,string root,string icon,string arguments="") {
        Type type=Type.GetTypeFromProgID("WScript.Shell");dynamic shell=Activator.CreateInstance(type);dynamic shortcut=shell.CreateShortcut(file);
        shortcut.TargetPath=application;shortcut.Arguments=arguments;shortcut.WorkingDirectory=root;shortcut.IconLocation=icon+",0";shortcut.WindowStyle=1;shortcut.Save();
    }
    private static void Install(string app,string models,string features,bool register,Action<string> progress) {
        app=Path.GetFullPath(app);models=Path.GetFullPath(models);
        if(app.Length>110)throw new InvalidOperationException("Choose a shorter application folder, such as the suggested default. Deep folder paths can exceed Windows library limits.");
        if(Directory.Exists(app) && Directory.GetFileSystemEntries(app).Length>0 && !File.Exists(Path.Combine(app,".cueseek-install.json")))throw new InvalidOperationException("Choose an empty application folder or your existing CueRove installation.");
        progress("Preparing the included Python runtime...");string runtime=Path.Combine(app,".python");string python=Path.Combine(runtime,"python.exe");bool copyRuntime=!File.Exists(python);
        if(copyRuntime) {
            if(Directory.Exists(runtime))throw new InvalidOperationException("An incomplete private runtime needs repair. Keep your data and choose a new application folder.");
            string archive=Path.Combine(Root,"CueRove-Python.zip");Dictionary<string,object> metadata=CueRoveRuntime.Read(Path.Combine(Root,"CueRove-Python.json"));
            using(SHA256 hash=SHA256.Create())using(FileStream input=File.OpenRead(archive))if(BitConverter.ToString(hash.ComputeHash(input)).Replace("-","").ToLowerInvariant()!=(string)metadata["sha256"])throw new InvalidOperationException("The included runtime failed its integrity check. Download setup again.");
            runtime=Path.Combine(Path.GetTempPath(),"cs-python-"+Guid.NewGuid().ToString("N").Substring(0,8));ZipFile.ExtractToDirectory(archive,runtime);python=Path.Combine(runtime,"python.exe");
        }
        Run(python,"-I -c \"import sys,struct,venv,ensurepip,ssl;raise SystemExit(0 if sys.version_info[:2]==(3,13) and struct.calcsize('P')==8 else 1)\"",Root);
        progress("Installing CueRove program files...");
        Run(python,"-I "+CueRoveRuntime.Quote(Path.Combine(Root,"release_install.py"))+" --package "+CueRoveRuntime.Quote(Path.Combine(Root,"CueRove-Source.zip"))+" --destination "+CueRoveRuntime.Quote(app)+" --model-home "+CueRoveRuntime.Quote(models)+" --features "+features,Root);
        if(copyRuntime){CopyTree(runtime,Path.Combine(app,".python"));Directory.Delete(runtime,true);}
        string configFile=Path.Combine(app,"first-run.json");Dictionary<string,object> config=CueRoveRuntime.Read(configFile);config["python_executable"]=Path.Combine(app,".python","python.exe");CueRoveRuntime.Write(configFile,config);
        File.Copy(Path.Combine(Root,"CueRove-Launcher.exe"),Path.Combine(app,"CueRove.exe"),true);
        if(!String.Equals(Path.Combine(Root,"CueRove-SetupWindow.exe"),Path.Combine(app,"CueRove-Setup.exe"),StringComparison.OrdinalIgnoreCase))File.Copy(Path.Combine(Root,"CueRove-SetupWindow.exe"),Path.Combine(app,"CueRove-Setup.exe"),true);
        string markerFile=Path.Combine(app,".cueseek-install.json");Dictionary<string,object> marker=CueRoveRuntime.Read(markerFile);List<string> owned=new List<string>();foreach(object name in (IEnumerable)marker["owned_files"])owned.Add((string)name);owned.Add("CueRove.exe");owned.Add("CueRove-Setup.exe");marker["owned_files"]=owned;CueRoveRuntime.Write(markerFile,marker);
        if(register) {
            string icon=Path.Combine(app,"assets","cuerove.ico");Shortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"CueRove.lnk"),Path.Combine(app,"CueRove.exe"),app,icon);
            string menu=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"CueRove");Directory.CreateDirectory(menu);Shortcut(Path.Combine(menu,"CueRove.lnk"),Path.Combine(app,"CueRove.exe"),app,icon);
            Shortcut(Path.Combine(menu,"CueRove setup.lnk"),Path.Combine(app,"CueRove-Setup.exe"),app,icon,"--prepare");
            using(RegistryKey key=Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\CueRove")){key.SetValue("DisplayName","CueRove Preview");key.SetValue("InstallLocation",app);key.SetValue("DisplayVersion","0.2.0-preview.3");key.SetValue("DisplayIcon",icon);key.SetValue("UninstallString",CueRoveRuntime.Quote(Path.Combine(app,"CueRove-Setup.exe"))+" --uninstall");}
        }
    }
    private static TextBox Folder(Form form,string title,int top,string initial) {
        Label(form,title,24,top,560,23);TextBox field=new TextBox(){Left=24,Top=top+26,Width=485,Text=initial};form.Controls.Add(field);
        Button browse=new Button(){Left=520,Top=top+24,Width=75,Height=29,Text="Browse"};browse.Click+=(s,e)=>{using(FolderBrowserDialog dialog=new FolderBrowserDialog()){dialog.SelectedPath=field.Text;if(dialog.ShowDialog(form)==DialogResult.OK)field.Text=dialog.SelectedPath;}};form.Controls.Add(browse);return field;
    }
    private static void Installer() {
        using(Form form=Window("Install CueRove",425)) {
            Label heading=Label(form,"CueRove",24,19,570,40);heading.Font=new Font("Segoe UI",22,FontStyle.Bold);
            Label(form,"Python is included. Choose where CueRove and its search models will live.",24,72,570,45);
            TextBox application=Folder(form,"Application folder",125,Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","CueRove"));
            TextBox models=Folder(form,"Model storage - preserved when CueRove is removed",197,Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"CueRove","Models"));
            ComboBox profile=new ComboBox(){Left=24,Top=272,Width=570,DropDownStyle=ComboBoxStyle.DropDownList};profile.Items.AddRange(new object[]{"Core search features - models about 4.83 GB","Visual search only - model about 0.99 GB"});profile.SelectedIndex=0;form.Controls.Add(profile);
            Label status=Label(form,"Internet is needed for search components. This is an unsigned Windows preview.",24,313,570,45);
            Button install=new Button(){Text="Install and continue",Left=355,Top=371,Width=240,Height=34};form.Controls.Add(install);
            install.Click+=async (s,e)=>{install.Enabled=false;application.Enabled=false;models.Enabled=false;profile.Enabled=false;string app=application.Text;string modelFolder=models.Text;string selection=profile.SelectedIndex==0?"visual,speech,meaning,sound,faces":"visual";
                try{await Task.Run(()=>Install(app,modelFolder,selection,true,message=>form.BeginInvoke((Action)(()=>status.Text=message))));Process.Start(new ProcessStartInfo(Path.Combine(app,"CueRove-Setup.exe"),"--prepare"){UseShellExecute=true,WorkingDirectory=app});form.Close();}
                catch(Exception error){MessageBox.Show(form,error.Message,"CueRove setup",MessageBoxButtons.OK,MessageBoxIcon.Error);install.Enabled=true;application.Enabled=true;models.Enabled=true;profile.Enabled=true;}};
            Application.Run(form);
        }
    }
    private static void Preparation() {
        string configFile=Path.Combine(Root,"first-run.json");Dictionary<string,object> config=CueRoveRuntime.Read(configFile);string stateFile=Path.Combine(Root,"setup-state.json");Process worker=null;
        using(Form form=Window("Get CueRove ready",445)) {
            Label heading=Label(form,"Get CueRove ready",24,20,570,40);heading.Font=new Font("Segoe UI",20,FontStyle.Bold);
            Label status=Label(form,"Choose your search features, then prepare them once. Completed downloads are reused.",24,76,570,50);
            ProgressBar progress=new ProgressBar(){Left=24,Top=137,Width=570,Height=18,Style=ProgressBarStyle.Marquee,Visible=false};form.Controls.Add(progress);
            Label(form,"Model folder: "+(string)config["model_home"],24,173,570,44);
            string[] features={"visual","speech","meaning","sound","faces","mcp","explore","ocr"};string[] names={"Visual search (~0.99 GB)","Speech (~3.09 GB)","Meaning (~0.09 GB)","Sounds (~0.62 GB)","Faces (~0.04 GB)","MCP connection","Explore (+2.03 GB)","Screen text (optional runtime)"};HashSet<string> selected=new HashSet<string>();foreach(object feature in (IEnumerable)config["features"])selected.Add((string)feature);
            List<CheckBox> choices=new List<CheckBox>();for(int i=0;i<features.Length;i++){CheckBox box=new CheckBox(){Left=24+(i%2)*286,Top=230+(i/2)*30,Width=280,Height=27,Text=names[i],Tag=features[i],Checked=selected.Contains(features[i]),Enabled=i!=0};choices.Add(box);form.Controls.Add(box);}choices[0].Checked=true;
            Button prepare=new Button(){Text="Prepare / resume setup",Left=24,Top=360,Width=255,Height=36};Button launch=new Button(){Text="Launch CueRove",Left=340,Top=360,Width=255,Height=36,Enabled=false};form.Controls.Add(prepare);form.Controls.Add(launch);
            Label(form,"First setup may take several minutes. You can close and reopen this window.",24,408,570,28);
            bool dirty=false;
            prepare.Click+=(s,e)=>{try{
                List<string> enabled=new List<string>();foreach(CheckBox box in choices)if(box.Checked)enabled.Add((string)box.Tag);config["features"]=enabled;config["status"]="pending";CueRoveRuntime.Write(configFile,config);
                string started=Run((string)config["python_executable"],CueRoveRuntime.Quote(Path.Combine(Root,"setup_bootstrap.py")),Root);worker=Process.GetProcessById(Convert.ToInt32(CueRoveRuntime.Json.Deserialize<Dictionary<string,object>>(started)["pid"]));dirty=false;
                prepare.Enabled=false;launch.Enabled=false;progress.Visible=true;status.Text="Starting setup...";
            }catch(Exception error){MessageBox.Show(form,error.Message,"CueRove setup");}};
            launch.Click+=(s,e)=>{Process.Start(new ProcessStartInfo(Path.Combine(Root,"CueRove.exe")){UseShellExecute=true,WorkingDirectory=Root});form.Close();};
            foreach(CheckBox box in choices)box.CheckedChanged+=(s,e)=>{dirty=true;launch.Enabled=false;prepare.Text="Apply choices / prepare";};
            Timer timer=new Timer(){Interval=900};timer.Tick+=(s,e)=>{try{
                if(!File.Exists(stateFile))return;Dictionary<string,object> state=CueRoveRuntime.Read(stateFile);int pid=Convert.ToInt32(state["pid"]);
                if(worker!=null && !worker.HasExited && worker.Id!=pid)return;
                bool alive=false;if((string)state["status"]=="running")try{alive=!Process.GetProcessById(pid).HasExited;}catch{}
                status.Text=alive || (string)state["status"]!="running"?(string)state["detail"]:"Setup was interrupted. Choose Resume; completed downloads are retained.";
                progress.Visible=alive;prepare.Enabled=!alive;foreach(CheckBox box in choices)if((string)box.Tag!="visual")box.Enabled=!alive;
                if((string)state["status"]=="ready"){launch.Enabled=!dirty;prepare.Text=dirty?"Apply choices / prepare":"Check setup / apply choices";}
            }catch{}};timer.Start();Application.Run(form);timer.Stop();timer.Dispose();
        }
    }
    private static void Remove(string app) {
        app=Path.GetFullPath(app).TrimEnd(Path.DirectorySeparatorChar);string markerFile=Path.Combine(app,".cueseek-install.json");Dictionary<string,object> marker=CueRoveRuntime.Read(markerFile);
        if(((string)marker["application"]!="CueRove" && (string)marker["application"]!="CueSeek") || app==Path.GetPathRoot(app).TrimEnd(Path.DirectorySeparatorChar))throw new InvalidOperationException("This folder is not a CueRove installation.");
        string prefix=app+Path.DirectorySeparatorChar;
        try{string state=Path.Combine(app,"setup-state.json");if(File.Exists(state)){Dictionary<string,object> setup=CueRoveRuntime.Read(state);int pid=Convert.ToInt32(setup["pid"]);if((string)setup["status"]=="running" && CueRoveRuntime.Owned(pid,app))throw new InvalidOperationException("Setup is still running. Let it finish before removing CueRove.");}}catch(FileNotFoundException){}
        using(ManagementObjectSearcher query=new ManagementObjectSearcher("SELECT ProcessId FROM Win32_Process WHERE Name='python.exe'"))foreach(ManagementObject process in query.Get()){int pid=Convert.ToInt32(process["ProcessId"]);if(CueRoveRuntime.Owned(pid,app))try{Process running=Process.GetProcessById(pid);running.Kill();running.WaitForExit(10000);}catch{}}
        foreach(object value in (IEnumerable)marker["owned_files"]) {string target=Path.GetFullPath(Path.Combine(app,(string)value));if(!target.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("Unsafe program-file entry.");if(File.Exists(target))File.Delete(target);}
        foreach(string name in new[]{".venv",".speech-venv",".mcp-venv",".ocr-venv",".python"}) {string target=Path.GetFullPath(Path.Combine(app,name));if(!target.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("Unsafe runtime folder.");if(Directory.Exists(target)){if((File.GetAttributes(target)&FileAttributes.ReparsePoint)!=0)throw new InvalidOperationException("A runtime folder is linked elsewhere. Remove its link manually.");Directory.Delete(target,true);}}
        const string registry=@"Software\Microsoft\Windows\CurrentVersion\Uninstall\CueRove";using(RegistryKey key=Registry.CurrentUser.OpenSubKey(registry))if(key!=null && String.Equals((string)key.GetValue("InstallLocation"),app,StringComparison.OrdinalIgnoreCase))Registry.CurrentUser.DeleteSubKeyTree(registry);
        Type type=Type.GetTypeFromProgID("WScript.Shell");dynamic shell=Activator.CreateInstance(type);foreach(string shortcut in new[]{Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"CueRove.lnk"),Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"CueRove","CueRove.lnk"),Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"CueRove","CueRove setup.lnk")})if(File.Exists(shortcut)){dynamic link=shell.CreateShortcut(shortcut);if(String.Equals((string)link.WorkingDirectory,app,StringComparison.OrdinalIgnoreCase))File.Delete(shortcut);}
    }
    [STAThread]
    private static int Main(string[] args) {
        bool unattended=args.Length>0 && (args[0]=="--install-only" || args[0]=="--remove-only");
        try {
            if(args.Length==4 && args[0]=="--install-only"){Install(args[1],args[2],args[3],false,message=>{});return 0;}
            if(args.Length>=2 && args[0]=="--remove-only"){if(args.Length==4 && args[2]=="--wait-pid")try{Process.GetProcessById(Int32.Parse(args[3])).WaitForExit(30000);}catch{}Remove(args[1]);return 0;}
            Application.EnableVisualStyles();
            if(args.Length==1 && args[0]=="--uninstall") {
                if(MessageBox.Show("Remove CueRove program files and runtimes? Your recordings, model folder and local data will be preserved.","Remove CueRove",MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)return 0;
                string helper=Path.Combine(Path.GetTempPath(),"cuerove-remove-"+Guid.NewGuid().ToString("N")+".exe");File.Copy(Process.GetCurrentProcess().MainModule.FileName,helper);Process.Start(new ProcessStartInfo(helper,"--remove-only "+CueRoveRuntime.Quote(Root)+" --wait-pid "+Process.GetCurrentProcess().Id){UseShellExecute=false,CreateNoWindow=true});return 0;
            }
            if(args.Length==1 && args[0]=="--prepare")Preparation();else Installer();return 0;
        }catch(Exception error){if(unattended)File.WriteAllText(Path.Combine(Root,"installation-error.txt"),error.ToString());else MessageBox.Show(error.Message,"CueRove setup",MessageBoxButtons.OK,MessageBoxIcon.Error);return 1;}
    }
}
