using System;
using System.Collections.Generic;

namespace Events.EFModel.Entities;

public partial class Person
{
    public int Id { get; set; }

    public string? FirstName { get; set; }

    public string? LastName { get; set; }

    public string FirstNameTranscription { get; set; } = null!;

    public string LastNameTranscription { get; set; } = null!;

    public string? AddressLine { get; set; }

    public string? PostalCode { get; set; }

    public string? City { get; set; }

    public string? AddressCountry { get; set; }

    public string? Email { get; set; }

    public string? ContactPhone { get; set; }

    public DateOnly BirthDate { get; set; }

    public string DocumentNumber { get; set; } = null!;

    public string CountryCode { get; set; } = null!;

    public virtual Country CountryCodeNavigation { get; set; } = null!;

    public virtual ICollection<Registration> Registration { get; set; } = new List<Registration>();
}
