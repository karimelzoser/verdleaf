@extends('ar.layout')
@section('title',$title.' | فيردليف')
@if($entries->isNotEmpty())
    @section('alternate',route('section',$section))
@else
    @section('noindex','1')
@endif
@section('content')
<section class="wrap">
    <h1>{{$title}}.</h1>
    @foreach($entries as $e)
        <article class="chapter">
            <h2>{{$e->title_ar}}</h2>
            @if($e->status==='draft')
                <p>مسودة قيد المراجعة.</p>
            @endif
            @if($e->media)
                <figure class="entry-art"><img src="{{route('media.show',$e->media)}}" alt="{{$e->media->alt}}" loading="lazy"><figcaption>{{$e->media->credit}}</figcaption></figure>
            @endif
            <p class="prose">{{$e->body_ar}}</p>
            @if($e->document && (!$e->document->expires_at || !$e->document->expires_at->lt(today())))
                <p><a href="{{route('documents.download',$e->document)}}">تحميل المستند (PDF)</a></p>
            @endif
            @if($e->source_url && !preg_match('~^https?://(?:www\\.)?verdleaf\\.com(?:/|$)~i',$e->source_url))
                <a href="{{$e->source_url}}">المصدر أو المستند</a>
            @endif
        </article>
    @endforeach
    @if($entries->isEmpty() && in_array($section,['certifications','quality']))
        <a class="secondary" href="{{route('ar.enquiry','contact')}}">اطلب المستندات الحالية</a>
    @endif
    @if($section==='contact')
        <a class="primary" href="{{route('ar.enquiry','contact')}}">نموذج التواصل</a>
    @endif
</section>
@endsection
