<?php
use App\Models\User;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\Validator;
Artisan::command('verdleaf:admin {email}', function(){
 $email=mb_strtolower($this->argument('email'));$password=$this->secret('Set a unique password (at least 14 characters)');
 $data=Validator::make(['email'=>$email,'password'=>$password],['email'=>'required|email|max:255|unique:users,email','password'=>'required|string|min:14|max:128'])->validate();
 User::create(['name'=>'Administrator','email'=>$data['email'],'password'=>$data['password'],'role'=>'admin']);
 $this->info('Administrator created.');
});

Artisan::command('verdleaf:notify',function(){app(\App\Services\SendNotifications::class)->run();});
\Illuminate\Support\Facades\Schedule::command('verdleaf:notify')->everyFiveMinutes()->withoutOverlapping();

Artisan::command('verdleaf:staff {email} {role}',function(){
 $role=$this->argument('role');$email=mb_strtolower($this->argument('email'));$password=$this->secret('Set a unique password (at least 14 characters)');
 $d=Validator::make(compact('role','email','password'),['role'=>'required|in:editor,quality,sales,analytics','email'=>'required|email|max:255|unique:users,email','password'=>'required|string|min:14|max:128'])->validate();
 User::create(['name'=>ucfirst($role),'email'=>$email,'password'=>$password,'role'=>$role]);$this->info('Staff account created.');
});

Artisan::command('verdleaf:mfa-enroll {email}',function(){
 $u=User::where('email',mb_strtolower($this->argument('email')))->firstOrFail();
 if(!$this->confirm('Reset MFA and revoke all existing sessions for this account?'))return;
 $secret=\App\Services\StaffSecurity::generateSecret();$codes=[];for($i=0;$i<8;$i++)$codes[]=bin2hex(random_bytes(12));
 $u->forceFill(['totp_secret'=>$secret,'recovery_hashes'=>array_map(fn($c)=>\Illuminate\Support\Facades\Hash::make($c),$codes),'last_totp_step'=>null,'session_version'=>$u->session_version+1])->save();
 \App\Services\StaffSecurity::event($u->id,'mfa_enrolled');
 $this->warn('Private terminal only. Configure a time-based authenticator (SHA1, 6 digits, 30 seconds). Never share or log this secret.');
 $this->line('Secret: '.$secret);$this->line('Single-use recovery codes:');foreach($codes as $c)$this->line($c);
});
Artisan::command('verdleaf:revoke {email} {--disable}',function(){
 $u=User::where('email',mb_strtolower($this->argument('email')))->firstOrFail();
 $u->forceFill(['session_version'=>$u->session_version+1,'disabled_at'=>$this->option('disable')?now():$u->disabled_at])->save();
 \App\Services\StaffSecurity::event($u->id,$this->option('disable')?'account_disabled':'sessions_revoked');$this->info('Staff access updated.');
});

Artisan::command('verdleaf:release-check',function(){
 $checks=[
  'Production environment'=>app()->environment('production'),
  'Debug disabled'=>!config('app.debug'),
  'Approved HTTPS canonical host'=>rtrim((string)config('app.url'),'/')==='https://verdleaf.com',
  'Application encryption key configured'=>strlen((string)config('app.key'))>20,
  'Preview disabled only for release'=>!config('verdleaf.preview'),
  'MySQL configured'=>config('database.default')==='mysql',
  'Secure and HTTP-only session cookies'=>config('session.secure')===true&&config('session.http_only')===true,
  'Mandatory staff MFA'=>\App\Services\StaffSecurity::required(),
  'Sales notification recipient configured'=>filter_var(config('verdleaf.sales_email'),FILTER_VALIDATE_EMAIL)!==false,
  'Real mail transport configured'=>in_array(config('mail.default'),['smtp','ses','mailgun','postmark','resend'],true),
 ];
 try{
  \Illuminate\Support\Facades\DB::connection()->getPdo();
  $checks['Database connection']=true;
  $checks['At least one enabled MFA-enrolled administrator']=User::where('role','admin')->whereNull('disabled_at')->whereNotNull('totp_secret')->exists();
  $checks['No enabled staff without MFA enrollment']=!User::whereNull('disabled_at')->whereNull('totp_secret')->exists();
  $checks['At least 44 approved products']=\App\Models\Product::where('status','published')->count()>=44;
  $checks['At least 122 approved commercial forms']=\App\Models\Variant::where('status','published')->count()>=122;
  $checks['All published products and forms meet commercial data and photo gates']=\App\Models\Product::where('status','published')->get()->every(fn($p)=>!\App\Services\CommercialReadiness::productMissing($p));
  $checks['Approved privacy information']=\App\Models\ContentEntry::where('type','privacy')->where('status','published')->whereNotNull('title_ar')->whereNotNull('body_ar')->exists();
  $checks['No published expired certificates']=!\App\Models\ContentEntry::where('type','certificate')->where('status','published')->where('expires_at','<',today())->exists();
 }catch(\Throwable $e){$checks['Database and release records available']=false;}
 $this->table(['Release prerequisite','Status'],array_map(fn($name,$ok)=>[$name,$ok?'PASS':'BLOCKED'],array_keys($checks),array_values($checks)));
 $this->warn('Configuration checks only: does not verify DNS, real mail delivery, backup restore, security testing, content completeness or client approval.');
 if(in_array(false,$checks,true)){$this->error('Release prerequisites incomplete.');return 1;}
 $this->info('Configuration prerequisites passed. Complete the manual launch acceptance checklist.');return 0;
})->purpose('Read-only production configuration and minimum data preflight; never exposes secrets');

Artisan::command('verdleaf:import-catalogue-media {directory} {--apply}',function(){
 try{$result=app(\App\Services\CatalogueMediaImport::class)->run($this->argument('directory'),(bool)$this->option('apply'));}
 catch(\Throwable $e){$this->error($e->getMessage());return 1;}
 $this->table(['Metric','Count'],array_map(fn($k,$v)=>[$k,$v],array_keys($result),array_values($result)));
 $this->info($this->option('apply')?'Draft attachments updated; no products or forms published.':'Dry run only; use --apply after review.');
 return $result['missing_records']?1:0;
})->purpose('Validate and attach a checksum-verified catalogue media bundle to draft records only');
