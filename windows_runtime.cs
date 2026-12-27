using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Management;
using System.Net;
using System.Net.NetworkInformation;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;

internal static class CueRoveRuntime {
    internal static readonly JavaScriptSerializer Json=new JavaScriptSerializer(){MaxJsonLength=12000000};
    internal static Dictionary<string,object> Read(string file){return Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(file));}
    internal static void Write(string file,object value){File.WriteAllText(file,Json.Serialize(value),new UTF8Encoding(false));}
    internal static string Quote(string value){if(value.Contains("\""))throw new ArgumentException("Invalid path.");return "\""+value+"\"";}
    internal static bool Owned(int pid,string root) {
        try {using(ManagementObjectSearcher query=new ManagementObjectSearcher("SELECT CommandLine FROM Win32_Process WHERE ProcessId="+pid))
            foreach(ManagementObject item in query.Get()) {string command=(string)item["CommandLine"];return command!=null && command.Replace('/','\\').IndexOf(Path.GetFullPath(root).TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase)>=0;}}
        catch{}return false;
    }
    private static bool Healthy(int port){try{HttpWebRequest request=(HttpWebRequest)WebRequest.Create("http://127.0.0.1:"+port+"/_stcore/health");request.Timeout=1500;request.Proxy=null;request.AllowAutoRedirect=false;using(HttpWebResponse response=(HttpWebResponse)request.GetResponse())return response.StatusCode==HttpStatusCode.OK;}catch{return false;}}
    private static int Existing(string root) {
        string state=Path.Combine(root,".runtime","server.json");
        if(File.Exists(state))try{Dictionary<string,object> saved=Read(state);int port=Convert.ToInt32(saved["port"]);if(port>=8501 && port<=8520 && Owned(Convert.ToInt32(saved["pid"]),root) && Healthy(port))return port;}catch{}
        try {using(ManagementObjectSearcher query=new ManagementObjectSearcher("SELECT ProcessId,CommandLine FROM Win32_Process WHERE Name='python.exe'"))
            foreach(ManagementObject item in query.Get()) {string command=(string)item["CommandLine"];if(command==null || command.IndexOf("streamlit",StringComparison.OrdinalIgnoreCase)<0 || !Owned(Convert.ToInt32(item["ProcessId"]),root))continue;
                Match match=Regex.Match(command,@"--server\.port(?:=|\s+)(\d+)");int port=match.Success?Int32.Parse(match.Groups[1].Value):8501;
                if(port>=8501 && port<=8520 && Healthy(port))return port;}}
        catch{}return 0;
    }
    internal static string Start(string root) {
        root=Path.GetFullPath(root);string firstRun=Path.Combine(root,"first-run.json");
        if(File.Exists(firstRun) && (string)Read(firstRun)["status"]!="ready") {Process.Start(new ProcessStartInfo(Path.Combine(root,"CueRove-Setup.exe"),"--prepare"){UseShellExecute=true,WorkingDirectory=root});return null;}
        string python=Path.Combine(root,".venv","Scripts","python.exe");if(!File.Exists(python))throw new InvalidOperationException("Open CueRove setup to prepare the application first.");
        string mutexName;using(SHA256 hash=SHA256.Create())mutexName="Local\\CueRove-"+BitConverter.ToString(hash.ComputeHash(Encoding.UTF8.GetBytes(root.ToLowerInvariant()))).Replace("-","").Substring(0,24);
        using(Mutex gate=new Mutex(false,mutexName)) {
            try {if(!gate.WaitOne(90000))throw new InvalidOperationException("CueRove is already starting. Please try again shortly.");}catch(AbandonedMutexException){}
            try {
                int port=Existing(root);if(port!=0)return "http://127.0.0.1:"+port;
                HashSet<int> occupied=new HashSet<int>();foreach(IPEndPoint endpoint in IPGlobalProperties.GetIPGlobalProperties().GetActiveTcpListeners())occupied.Add(endpoint.Port);
                for(int candidate=8501;candidate<=8520;candidate++)if(!occupied.Contains(candidate)){port=candidate;break;}
                if(port==0)throw new InvalidOperationException("No local app port is available.");
                string runtime=Path.Combine(root,".runtime");Directory.CreateDirectory(runtime);
                ProcessStartInfo info=new ProcessStartInfo(python,Quote(Path.Combine(root,"server_bootstrap.py"))+" "+port);
                info.WorkingDirectory=root;info.UseShellExecute=false;info.CreateNoWindow=true;info.RedirectStandardError=true;info.RedirectStandardOutput=true;
                Process starter=Process.Start(info);string started=starter.StandardOutput.ReadToEnd();string error=starter.StandardError.ReadToEnd();starter.WaitForExit();
                if(starter.ExitCode!=0)throw new InvalidOperationException("CueRove could not start: "+error);
                Process server=Process.GetProcessById(Convert.ToInt32(Json.Deserialize<Dictionary<string,object>>(started)["pid"]));
                for(int attempt=0;attempt<120;attempt++) {
                    if(server.HasExited)throw new InvalidOperationException("CueRove could not start. Open setup to check the installation.");
                    if(Healthy(port)){Write(Path.Combine(runtime,"server.json"),new {port=port,pid=server.Id,url="http://127.0.0.1:"+port});return "http://127.0.0.1:"+port;}
                    Thread.Sleep(500);
                }
                throw new InvalidOperationException("CueRove is taking longer to start. Check the setup window or try reopening it.");
            } finally {gate.ReleaseMutex();}
        }
    }
}
