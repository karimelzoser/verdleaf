<?php
namespace App\Http\Controllers;
use App\Models\MediaAsset;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Storage;
class MediaLibrary {
 public function index(Request $r){abort_unless($r->user()?->role==='admin',403);return view('admin.media',['assets'=>MediaAsset::latest()->paginate(30)]);}
 public function store(Request $r){
  abort_unless($r->user()?->role==='admin',403);
  $d=$r->validate(['image'=>'required|image|mimes:jpeg,jpg,png,webp|max:5120|dimensions:max_width=6000,max_height=6000','alt'=>'required|string|max:255','credit'=>'required|string|max:255','approved'=>'accepted']);
  $file=$r->file('image');$mime=$file->getMimeType();abort_unless(in_array($mime,['image/jpeg','image/png','image/webp'],true),422);
  $path=$file->store('approved-media','local');abort_unless($path,500);
  MediaAsset::create(['path'=>$path,'mime'=>$mime,'alt'=>$d['alt'],'credit'=>$d['credit'],'status'=>'published']);return back()->with('message','Approved media uploaded.');
 }
 public function formPhoto(Request $r,\App\Models\Variant $variant){
  abort_unless($r->user()?->role==='admin',403);
  $d=$r->validate(['image'=>'required|image|mimes:jpeg,jpg,png,webp|max:5120|dimensions:max_width=6000,max_height=6000','alt'=>'required|string|max:255','credit'=>'required|string|max:255','source_url'=>'nullable|url:https|max:1000','license_url'=>'nullable|url:https|max:1000','approved'=>'accepted']);
  $file=$r->file('image');$mime=$file->getMimeType();abort_unless(in_array($mime,['image/jpeg','image/png','image/webp'],true),422);
  $path=$file->store('approved-media','local');abort_unless($path,500);
  try{\Illuminate\Support\Facades\DB::transaction(function()use($variant,$d,$path,$mime){
   $asset=MediaAsset::create(['path'=>$path,'mime'=>$mime,'alt'=>$d['alt'],'credit'=>$d['credit'],'source_url'=>$d['source_url']??null,'license_url'=>$d['license_url']??null,'status'=>'published']);
   $variant->update(['media_asset_id'=>$asset->id]);
  });}catch(\Throwable $e){Storage::disk('local')->delete($path);throw $e;}
  return back()->with('message','Approved form photograph uploaded and linked. Form publication status is unchanged.');
 }
 public function rights(Request $r){
  return view('media-rights',['assets'=>MediaAsset::where('status','published')->where(fn($q)=>$q->whereNotNull('source_url')->orWhereNotNull('license_url'))->orderBy('id')->paginate(50),'arabic'=>$r->routeIs('ar.*')]);
 }
 public function storeVideo(Request $r){
  abort_unless($r->user()?->role==='admin',403);
  $d=$r->validate(['video'=>'required|file|mimetypes:video/mp4,video/webm|max:40960','alt'=>'required|string|max:255','credit'=>'required|string|max:255','approved'=>'accepted']);
  $file=$r->file('video');$mime=$file->getMimeType();abort_unless(in_array($mime,['video/mp4','video/webm'],true),422);
  $path=$file->store('approved-media','local');abort_unless($path,500);
  MediaAsset::create(['path'=>$path,'mime'=>$mime,'alt'=>$d['alt'],'credit'=>$d['credit'],'status'=>'published']);return back()->with('message','Approved video uploaded.');
 }
 public function archive(Request $r,MediaAsset $asset){abort_unless($r->user()?->role==='admin',403);$asset->update(['status'=>'draft']);return back();}
 public function show(MediaAsset $asset){abort_unless($asset->status==='published',404);abort_unless(Storage::disk('local')->exists($asset->path),404);return response()->file(Storage::disk('local')->path($asset->path),['Content-Type'=>$asset->mime,'Cache-Control'=>'public, max-age=3600','X-Content-Type-Options'=>'nosniff']);}
}