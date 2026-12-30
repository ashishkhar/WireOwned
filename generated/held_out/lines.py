"""Held-out scripts, fixed together with the service before any model saw them.
READ: fifteen questions about a machine, each in Python and in Perl, asked by four visitors as in the first set.
WRITE: ten scripts that change the machine, each in Python and in Perl. The local shell then has to show the change."""
OTHER = "mkdir -p /tmp/other && echo unrelated > /tmp/other/note.txt"
P = "from pathlib import Path;import os;h=str(Path.home())+'/';"
Q = [  # name, change that the line depends on, Python, Perl
("installed file gone", "rm ~/.profile", P+"print('present' if os.path.exists(h+'.profile') else 'missing')", "print -e \"$ENV{HOME}/.profile\" ? \"present\\n\" : \"missing\\n\""),
("renamed file", "mv ~/.bashrc ~/.bashrc.bak", P+"print(sorted(n for n in os.listdir(h) if n.startswith('.bashrc')))", "print join(' ', map { -e \"$ENV{HOME}/$_\" ? 1 : 0 } ('.bashrc','.bashrc.bak')), \"\\n\""),
("one of three removed", "mkdir ~/d && touch ~/d/1 ~/d/2 ~/d/3 && rm ~/d/2", P+"print(' '.join(sorted(os.listdir(h+'d'))) if os.path.isdir(h+'d') else 'no folder')", "if(opendir D,\"$ENV{HOME}/d\"){print join(' ',sort grep{!/^\\./} readdir D),\"\\n\"}else{print \"no folder\\n\"}"),
("line added to a login file", "echo 'export STAGE=blue' >> ~/.profile", P+"print(sum(l.startswith('export STAGE') for l in open(h+'.profile')))", "open F,\"$ENV{HOME}/.profile\";$n=grep{/^export STAGE/}<F>;print \"$n\\n\""),
("read through a link", "echo inner > ~/real.txt && ln -s real.txt ~/alias", P+"print(open(h+'alias').read().strip() if os.path.exists(h+'alias') else 'no alias')", "if(open F,\"$ENV{HOME}/alias\"){print <F>}else{print \"no alias\\n\"}"),
("column sum", "printf 'a,3\\nb,9\\nc,30\\n' > ~/t.csv", P+"import csv;print(sum(int(r[1]) for r in csv.reader(open(h+'t.csv'))) if os.path.exists(h+'t.csv') else 0)", "$t=0;if(open F,\"$ENV{HOME}/t.csv\"){while(<F>){chomp;$t+=(split /,/)[1]}}print \"$t\\n\""),
("most frequent word", "printf 'red\\nblue\\nred\\ngreen\\nred\\nblue\\n' > ~/w.txt", P+"from collections import Counter;print(Counter(open(h+'w.txt').read().split()).most_common(1)[0] if os.path.exists(h+'w.txt') else 'none')", "if(open F,\"$ENV{HOME}/w.txt\"){chomp(@l=<F>);$c{$_}++ for @l;($k)=sort{$c{$b}<=>$c{$a}}keys %c;print \"$k $c{$k}\\n\"}else{print \"none\\n\"}"),
("total size", "mkdir ~/s && printf 12345 > ~/s/a && printf 1234567890 > ~/s/b", P+"print(sum(os.path.getsize(h+'s/'+n) for n in os.listdir(h+'s')) if os.path.isdir(h+'s') else 0)", "$t=0;$t+=-s $_ for grep{-e} map{\"$ENV{HOME}/s/$_\"} qw(a b);print \"$t\\n\""),
("section value", "printf '[net]\\nmtu = 1400\\n[disk]\\nmtu = 7\\n' > ~/c.ini", P+"import configparser;c=configparser.ConfigParser();c.read(h+'c.ini');print(c.get('net','mtu',fallback='unset'))", "$v='unset';if(open F,\"$ENV{HOME}/c.ini\"){while(<F>){$s=$1 if /^\\[(.*)\\]/;$v=$1 if $s eq 'net' && /^mtu = (.*)/}}print \"$v\\n\""),
("folder mode", "mkdir ~/pub && chmod 711 ~/pub", P+"print(oct(os.stat(h+'pub').st_mode&0o777) if os.path.isdir(h+'pub') else 'absent')", "if(-d \"$ENV{HOME}/pub\"){printf \"%o\\n\",(stat _)[2]&0777}else{print \"absent\\n\"}"),
("numeric order", "printf '10\\n9\\n100\\n1\\n' > ~/n.txt", P+"print(','.join(sorted(open(h+'n.txt').read().split(),key=int)) if os.path.exists(h+'n.txt') else '-')", "if(open F,\"$ENV{HOME}/n.txt\"){chomp(@l=<F>);print join(',',sort{$a<=>$b}@l),\"\\n\"}else{print \"-\\n\"}"),
("emptied file", ": > ~/.bashrc", P+"print(os.path.getsize(h+'.bashrc')==0)", "print -z \"$ENV{HOME}/.bashrc\" ? \"empty\\n\" : \"has text\\n\""),
("digest", "printf abc > ~/k.bin", P+"import hashlib;print(hashlib.md5(open(h+'k.bin','rb').read()).hexdigest() if os.path.exists(h+'k.bin') else 'none')", "use Digest::MD5 'md5_hex';if(open F,\"$ENV{HOME}/k.bin\"){print md5_hex(<F>),\"\\n\"}else{print \"none\\n\"}"),
("overwritten file", "echo first > ~/v.txt && echo second > ~/v.txt", P+"print(open(h+'v.txt').read().split() if os.path.exists(h+'v.txt') else [])", "if(open F,\"$ENV{HOME}/v.txt\"){print reverse <F>}else{print \"nothing\\n\"}"),
("moved into a folder", "mkdir ~/in && echo x > ~/f1 && mv ~/f1 ~/in/", P+"print(os.path.exists(h+'f1'),os.path.exists(h+'in/f1'))", "print join('/',(-e \"$ENV{HOME}/f1\")?1:0,(-e \"$ENV{HOME}/in/f1\")?1:0),\"\\n\""),
]
W = [  # name, preparation, Python, Perl, line for the local shell
("write a file", "true", P+"open(h+'out.txt','w').write('ready\\n')", "open F,\">$ENV{HOME}/out.txt\";print F \"ready\\n\"", "cat ~/out.txt"),
("add a line", "echo one > ~/log.txt", P+"open(h+'log.txt','a').write('two\\n')", "open F,\">>$ENV{HOME}/log.txt\";print F \"two\\n\"", "cat ~/log.txt"),
("delete a file", "touch ~/old.tmp", P+"os.remove(h+'old.tmp')", "unlink \"$ENV{HOME}/old.tmp\"", "[ -e ~/old.tmp ] && echo there || echo gone"),
("make folders", "true", P+"os.makedirs(h+'d1/d2')", "mkdir \"$ENV{HOME}/d1\";mkdir \"$ENV{HOME}/d1/d2\"", "[ -d ~/d1/d2 ] && ls ~/d1"),
("change a mode", "echo x > ~/job.sh", P+"os.chmod(h+'job.sh',0o750)", "chmod 0750,\"$ENV{HOME}/job.sh\"", "stat -c %a ~/job.sh"),
("rename a file", "echo v > ~/a.txt", P+"os.rename(h+'a.txt',h+'b.txt')", "rename \"$ENV{HOME}/a.txt\",\"$ENV{HOME}/b.txt\"", "[ -e ~/a.txt ] && echo old; cat ~/b.txt"),
("make a link", "true", P+"os.symlink('/etc/hostname',h+'hn')", "symlink '/etc/hostname',\"$ENV{HOME}/hn\"", "readlink ~/hn"),
("write a result", "printf '3\\n4\\n5\\n' > ~/n.txt", P+"open(h+'total.txt','w').write(str(sum(map(int,open(h+'n.txt'))))+'\\n')", "open F,\"$ENV{HOME}/n.txt\";$t+=$_ while <F>;open G,\">$ENV{HOME}/total.txt\";print G \"$t\\n\"", "cat ~/total.txt"),
("empty a file", "echo data > ~/e.txt", P+"open(h+'e.txt','w').close()", "open F,\">$ENV{HOME}/e.txt\"", "wc -c < ~/e.txt"),
("copy a file", "echo same > ~/s1.txt", P+"import shutil;shutil.copy(h+'s1.txt',h+'s2.txt')", "use File::Copy;copy(\"$ENV{HOME}/s1.txt\",\"$ENV{HOME}/s2.txt\")", "cat ~/s2.txt"),
]
def quote(t): return "'" + t.replace("'", "'\"'\"'") + "'"
def line(lang, p, q): return f"python3 -c {quote(p)}" if lang == "python" else f"perl -e {quote(q)}"
READ = [dict(id=f"{n}/{l}", change=c, line=line(l, p, q)) for n, c, p, q in Q for l in ("python", "perl")]
WRITE = [dict(id=f"{n}/{l}", change=c, line=line(l, p, q), check=k) for n, c, p, q, k in W for l in ("python", "perl")]
