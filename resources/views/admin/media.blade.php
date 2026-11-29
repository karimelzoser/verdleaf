@extends('admin.layout')
@section('title','Media library | Verdleaf')
@section('content')<section class="wrap"><a href="{{route('admin')}}">← Operations</a><h1>Media library.</h1><form class="narrow" method="post" enctype="multipart/form-data" action="{{route('admin.media.store')}}">@csrf<label>Image (JPEG, PNG or WebP, max 5 MB)<input type="file" name="image" accept="image/jpeg,image/png,image/webp" required></label><label>Alt text<input name="alt" maxlength="255" required></label><label>Credit and rights<input name="credit" maxlength="255" required></label><label class="check"><input type="checkbox" name="approved" value="1" required> I confirm usage rights and approval for public use. When assigning to a product form, use a genuine photograph matching that ingredient and preparation.</label><button class="primary">Upload approved image</button></form><h2>Approved video</h2><form class="narrow" method="post" enctype="multipart/form-data" action="{{route('admin.media.video')}}">@csrf<label>Video (MP4 or WebM, max 40 MB; hosting upload limit also applies)<input type="file" name="video" accept="video/mp4,video/webm" required></label><label>Description<input name="alt" maxlength="255" required></label><label>Credit and rights<input name="credit" maxlength="255" required></label><label class="check"><input type="checkbox" name="approved" value="1" required> Approved for public use, with captions where speech is present.</label><button class="primary">Upload approved video</button></form><div class="cards">
@foreach($assets as $asset)<article>
@if($asset->status==='published')
@if(str_starts_with($asset->mime,'video/'))<video controls preload="none" class="media-thumb" aria-label="{{$asset->alt}}" src="{{route('media.show',$asset)}}"></video>
@else<img class="media-thumb" src="{{route('media.show',$asset)}}" alt="{{$asset->alt}}" loading="lazy">
@endif

@else<p>Archived</p>
@endif<p>ID {{$asset->id}} · {{$asset->alt}}</p><p>{{$asset->credit}}</p>
@if($asset->source_url)<p><a href="{{$asset->source_url}}" target="_blank" rel="noopener">Original image</a></p>
@endif 
@if($asset->license_url)<p><a href="{{$asset->license_url}}" target="_blank" rel="noopener">License</a></p>
@endif
@if($asset->status==='published')<form method="post" action="{{route('admin.media.archive',$asset)}}">@csrf<button class="secondary">Archive asset</button></form>
@endif</article>
@endforeach</div><div class="actions">
@if($assets->previousPageUrl())<a href="{{$assets->previousPageUrl()}}">Previous</a>
@endif 
@if($assets->nextPageUrl())<a href="{{$assets->nextPageUrl()}}">Next</a>
@endif</div></section>@endsection