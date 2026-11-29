@extends($arabic?'ar.layout':'layout')
@section('title',$arabic?'حقوق الصور | فيردليف':'Media rights | Verdleaf')
@section('noindex','1')
@section('content')
<section class="wrap">
<h1>{{$arabic?'حقوق الصور':'Media rights'}}</h1>
<p>{{$arabic?'معلومات حقوق الاستخدام للصور المرخصة.':'Usage rights for licensed photography.'}}</p>
@foreach($assets as $asset)
<article class="variant"><h2>{{$asset->alt}}</h2><p>{{$asset->credit}}</p>
@if($asset->source_url)<a href="{{$asset->source_url}}" target="_blank" rel="noopener">{{$arabic?'الصورة الأصلية':'Original image'}}</a>@endif
@if($asset->license_url)<a href="{{$asset->license_url}}" target="_blank" rel="noopener">{{$arabic?'الترخيص':'License'}}</a>@endif
</article>
@endforeach
{{ $assets->links() }}
</section>
@endsection
