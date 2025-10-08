$(function(){
  // Express interest button fills the select and scrolls to form
  $('.express-interest').on('click', function(){
    var cat = $(this).data('cat');
    $('#breedInput').val(cat);
    $('html, body').animate({ scrollTop: $('#adopt').offset().top - 20 }, 400);
    $('#name').focus();
  });

  // Breed search suggestions
  var breedTimer = null;
  $('#breedSearch').on('input', function(){
    var q = $(this).val().trim();
    clearTimeout(breedTimer);
    if(!q){ $('#breedSuggestions').hide().empty(); return; }
    breedTimer = setTimeout(function(){
      $.getJSON('/breeds', { q: q }).done(function(data){
        var $list = $('#breedSuggestions').empty();
        if(!data || !data.length){ $list.hide(); return; }
        data.forEach(function(b){
          var $item = $('<a href="#" class="list-group-item list-group-item-action">').text(b.name);
          $item.data('breed', b.name);
          $list.append($item);
        });
        $list.show();
      }).fail(function(){
        $('#breedSuggestions').hide().empty();
      });
    }, 300);
  });

  // Click suggestion to set breed input and scroll to form
  $('#breedSuggestions').on('click', 'a', function(e){
    e.preventDefault();
    var breed = $(this).data('breed');
    $('#breedInput').val(breed);
    $('#breed_id').val($(this).data('id') || '');
    // fetch and show breed info
    $.getJSON('/breed_info', { q: breed }).done(function(info){
      if(!info || !info.name){ $('#breedInfo').hide(); return; }
      $('#breedName').text(info.name);
      $('#breedDesc').text(info.description || info.temperament || '');
      $('#breedTemp').text(info.temperament ? 'Temperament: ' + info.temperament : '');
      if(info.image){
        $('#breedImageWrap').html('<img src="'+info.image+'" class="img-fluid">');
      } else { $('#breedImageWrap').empty(); }
      $('#breedInfo').show();
    }).fail(function(){ $('#breedInfo').hide(); });
    $('#breedSuggestions').hide().empty();
    $('html, body').animate({ scrollTop: $('#adopt').offset().top - 20 }, 400);
    $('#name').focus();
  });

  // Basic form validation
  $('#adoptForm').on('submit', function(e){
    var form = this;
    var valid = true;
    var name = $('#name').val().trim();
    var email = $('#email').val().trim();
  var cat = $('#breedInput').val();

    if(!name){
      valid = false; $('#name').addClass('is-invalid');
    } else { $('#name').removeClass('is-invalid'); }

    var emailRe = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
    if(!email || !emailRe.test(email)){
      valid = false; $('#email').addClass('is-invalid');
    } else { $('#email').removeClass('is-invalid'); }

    if(!cat){
      valid = false; $('#breedInput').addClass('is-invalid');
    } else { $('#breedInput').removeClass('is-invalid'); }

    if(!valid){
      e.preventDefault();
      return false;
    }

    // show a quick confirmation message before submit
    $('button[type=submit]', form).prop('disabled', true).text('Sending...');
  });
});
